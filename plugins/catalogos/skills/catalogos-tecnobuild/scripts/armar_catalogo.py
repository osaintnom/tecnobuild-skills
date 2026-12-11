#!/usr/bin/env python3
"""Arma el catálogo TECNO.BUILD (HTML para Figma + PDF A4) desde el Excel maestro.

Uso:
    python3 armar_catalogo.py CARPETA_PROVEEDOR --titulo "Herrajes para cocina y vestidor" --edicion 11.2026 --salida NOMBRE

    CARPETA_PROVEEDOR   ej. HNOSS-2026.8 (tiene TB-catalogo-*.xlsx e imagenes/)
    --salida            nombre de la carpeta de entrega, SIN el nombre del proveedor
                        (ej. Catalogo-Herrajes-2026.11).

Salida:
    ENTREGABLES/TECNOBUILD-<salida>.pdf   (solo el PDF)
    PROCESAMIENTO/_figma/<salida>/:
    TECNOBUILD-<salida>.html      + img/ + fuentes/  para importar a Figma
    faltantes.md                  fotos sin editar, dudas abiertas, avisos

Control de marca: si en el HTML aparece el nombre del proveedor, un código del
proveedor o datos de contacto de fábrica, el script NO genera el PDF y lo avisa.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from collections import OrderedDict

from openpyxl import load_workbook

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import rutas  # noqa: E402

MARCA = rutas.MARCA                      # marca de la skill (copia de tecnobuild-base)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

SWATCH = {"Gris nube": "#4A4B4D", "Blanco nube": "#ECEAE4", "Gris grafito": "#3A3B3D", "Cromado": "#C9CCCF",
          "Nano plata": "#B4B6B8", "Naranja": "#C47A3F", "Café claro": "#A88B6E", "Gris claro": "#BDBBB5",
          "Gris oscuro": "#5C5C5A", "Verde Moran": "#7E8B7A", "Verde": "#5F7F5A", "Negro": "#1C1C1C", "Gris": "#8A8C8E"}


def leer_hoja(wb, nombre):
    ws = wb[nombre]
    cab = [c.value for c in ws[1]]
    return [dict(zip(cab, r)) for r in ws.iter_rows(min_row=2, values_only=True) if any(v not in (None, "") for v in r)]


def e(t):
    return html.escape("" if t is None else str(t))


def prohibidos(carpeta, modelos):
    """Palabras y códigos que nunca pueden aparecer en la entrega."""
    cfg = os.path.join(carpeta, "datos", "prohibidos.json")
    lista = json.load(open(cfg, encoding="utf-8")) if os.path.exists(cfg) else []
    cods = set()
    for m in modelos:
        for c in re.split(r"\s*/\s*", str(m.get("Código proveedor") or "")):
            if len(c) >= 6:
                cods.add(c)
    return lista, sorted(cods)


def preparar_imagen(origen, destino, lado=1500):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    if shutil.which("sips"):
        subprocess.run(["sips", "-Z", str(lado), "-s", "format", "jpeg", "-s", "formatOptions", "82", origen, "--out", destino],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        from PIL import Image
        im = Image.open(origen).convert("RGB")
        im.thumbnail((lado, lado))
        im.save(destino, quality=82)
    # sin metadatos del archivo original: sips reescribe el JPEG; igual se renombra con el código TB


def aspecto(ruta):
    """Ancho / alto de una imagen (sips)."""
    try:
        o = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", ruta], capture_output=True, text=True).stdout
        w = int(re.search(r"pixelWidth: (\d+)", o).group(1))
        h = int(re.search(r"pixelHeight: (\d+)", o).group(1))
        return w / h
    except Exception:
        return 0.72


def agrupar_tabla(mods):
    """Una fila por código base + variante; niveles, altos y colores se juntan."""
    filas = OrderedDict()
    for m in mods:
        clave = (m["Código base"], m.get("Variante") or "")
        f = filas.setdefault(clave, {"base": m["Código base"], "variante": m.get("Variante") or "", "mueble": m.get("Mueble (mm)"),
                                      "medida_txt": m.get("Medida / modelo") or "", "niveles": [], "anchos": [], "profs": [], "altos": [],
                                      "texto": m.get("Medida (texto)") or "", "detalle": m.get("Detalle") or "", "colores": []})
        for k, col in (("niveles", "Niveles"), ("anchos", "Ancho (mm)"), ("profs", "Prof. (mm)"), ("altos", "Alto (mm)"), ("colores", "Color")):
            v = m.get(col)
            if v not in (None, "") and v not in f[k]:
                f[k].append(v)
    return list(filas.values())


def paginar_indice(orden, cats, primera=650, resto=900, h_cat=36, h_fila=25):
    """Reparte el índice en páginas: [[(cat, [familias], es_continuación)], ...]."""
    por_cat = OrderedDict()
    for f in orden:
        por_cat.setdefault(f["Código TB"].split("-")[2][:2], []).append(f)
    paginas, actual, libre = [], [], primera
    for c, fams in por_cat.items():
        resto_fams, cont = list(fams), False
        while resto_fams:
            entran = int((libre - h_cat) // h_fila) * 2
            if entran < 2:
                paginas.append(actual)
                actual, libre = [], resto
                continue
            tramo, resto_fams = resto_fams[:entran], resto_fams[entran:]
            actual.append((c, tramo, cont))
            libre -= h_cat + h_fila * ((len(tramo) + 1) // 2)
            cont = True
    if actual:
        paginas.append(actual)
    return paginas


def sufijo_variante(v):
    return (v or "")[:1].upper()


def medir_familia(mods):
    """Datos de tamaño para decidir si la familia entra en media página."""
    filas = agrupar_tabla(mods)
    n_grp = len({f["variante"] for f in filas if f["variante"]})
    largas = sum(1 for f in filas if len(str(f["detalle"])) > 60 or len(str(f["texto"])) > 40)
    return {"filas": len(filas), "grupos": n_grp, "largas": largas}


def entra_en_media(medida):
    return medida["filas"] + medida["grupos"] <= 9 and medida["largas"] == 0


def planificar_paginas(orden, mods_de, compacto):
    """Lista de páginas; cada página = 1 familia, o 2 familias chicas de la misma categoría (modo compacto)."""
    paginas, i = [], 0
    while i < len(orden):
        f = orden[i]
        if compacto and i + 1 < len(orden) and not any((m.get("Foto modelo") or "") for m in mods_de[f["Código TB"]] + mods_de[orden[i + 1]["Código TB"]]):
            g = orden[i + 1]
            if (f["Código TB"].split("-")[2][:2] == g["Código TB"].split("-")[2][:2] and entra_en_media(medir_familia(mods_de[f["Código TB"]]))
                    and entra_en_media(medir_familia(mods_de[g["Código TB"]]))):
                paginas.append([f, g])
                i += 2
                continue
        paginas.append([f])
        i += 1
    return paginas


def pagina(cat, n_pag, total, edicion, cuerpo, clase=""):
    return f"""
<section class="page fam {clase}">
  <div class="logo">TECNO<span class="d">.</span>BUILD</div><div class="logobar"></div>
  <div class="tr">{e(cat['linea']) + ' · ' if cat['linea'] != cat['nombre'] else ''}{e(cat['nombre'])}<br>CATÁLOGO {e(edicion)}</div>
  {cuerpo}
  <div class="foot"><div><b>TECNO.BUILD</b> · Medidas en milímetros. Fotos ilustrativas.</div><div class="n">{n_pag:02d} / {total:02d}</div></div>
</section>"""


def tabla_familia(filas, cfg, multi_niv):
    """Encabezado y filas (html, alto px) de la tabla de modelos. Se omiten las columnas vacías."""
    hay_mod = any((f["mueble"] not in (None, "")) or f["medida_txt"] for f in filas)
    hay_med = any(f["anchos"] or f["texto"] for f in filas)
    hay_det = any(f["detalle"] for f in filas)
    todos_txt = all(f["mueble"] in (None, "") for f in filas)
    lab_mod = cfg.get("col_modelo") or ("MODELO" if todos_txt else "MUEBLE (MM)")
    lab_med = cfg.get("col_medida") or "ANCHO × PROF. × ALTO (MM)"
    if cfg.get("col_modelo") == "":
        hay_mod = False
    cab = "<th>CÓDIGO</th>" + (f"<th>{e(lab_mod)}</th>" if hay_mod else "") + ("<th>NIVELES</th>" if multi_niv else "") \
        + (f"<th>{e(lab_med)}</th>" if hay_med else "") + ("<th>DETALLE</th>" if hay_det else "")
    ncols = 1 + hay_mod + multi_niv + hay_med + hay_det
    filas_html, var_act = [], None
    for f in filas:
        if f["variante"] and f["variante"] != var_act:
            filas_html.append((f"<tr class='grp'><td colspan='{ncols}'>{e(f['variante'])}</td></tr>", 26))
            var_act = f["variante"]
        cod = f["base"] + (f"-{sufijo_variante(f['variante'])}" if f["variante"] else "")
        mueble = f"{f['mueble']}" if f["mueble"] not in (None, "") else e(f["medida_txt"])
        if f["anchos"]:
            alto = " / ".join(str(a) for a in f["altos"])
            med = f"{f['anchos'][0]} × {f['profs'][0]} × {alto}"
        else:
            med = e(f["texto"])
        niv = " / ".join(str(n) for n in f["niveles"]) if multi_niv else ""
        larga = len(str(f["detalle"])) > 60 or len(str(f["texto"])) > 40
        alto_f = (30 if larga else 19) if len(filas) > 18 else (34 if larga else 22)
        filas_html.append(("<tr><td class='pn'>" + e(cod) + "</td>" + (f"<td>{mueble}</td>" if hay_mod else "")
                           + (f"<td>{niv}</td>" if multi_niv else "") + (f"<td class='med'>{med}</td>" if hay_med else "")
                           + (f"<td class='med'>{e(f['detalle'])}</td>" if hay_det else "") + "</tr>", alto_f))
    return cab, filas_html


def paginas_grilla(fam, mods, img_rel, lab_extra="", avisos=None):
    """Catálogos de piezas: una tarjeta por modelo con su foto. Devuelve lista de cuerpos de página.
    Los modelos sin foto NO salen en el PDF (criterio del 10/12/2026): se avisan para pasarlos a Activo = No."""
    segs = [[x.strip() for x in str(m.get("Detalle") or "").split(" · ") if x.strip()] for m in mods]
    comunes = [x for x in (segs[0] if segs else []) if all(x in sg for sg in segs)]
    comun = " · ".join(comunes)
    sin_foto = [m for m in mods if not m.get("_img")]
    mods = [m for m in mods if m.get("_img")]
    if sin_foto and avisos is not None:
        avisos.append(f"{fam['Código TB']}: {len(sin_foto)} modelo(s) sin foto no salen en el PDF "
                      f"({', '.join(m['Código TB'] for m in sin_foto)}). Cargales foto o pasalos a Activo = No.")
    cards = []
    for m in mods:
        img = m.get("_img")
        foto = (f'<div class="ci" style="background-image:url({img})"></div>' if img
                else '<div class="ci vacia"><span>Sin foto</span></div>')
        nom = m.get("Nombre modelo") or ""
        med = m.get("Medida (texto)") or ""
        if not med and m.get("Ancho (mm)"):
            med = f"{m.get('Ancho (mm)')} × {m.get('Prof. (mm)')} × {m.get('Alto (mm)')} mm"
        extra = str(m.get("Medida / modelo") or "")
        if extra and lab_extra:
            med = f"{lab_extra} {extra} · {med}" if med else f"{lab_extra} {extra}"
        det = " · ".join(x for x in [y.strip() for y in str(m.get("Detalle") or "").split(" · ")] if x and x not in comunes)
        if nom and det.lower().startswith(nom.lower()):
            det = det[len(nom):].strip(" ·")
        cards.append(f"""<div class="card">{foto}<div class="cc">{e(m['Código TB'])}</div>"""
                     + (f'<div class="cn">{e(nom)}</div>' if nom else "")
                     + (f'<div class="cd">{e(det)}</div>' if det else "")
                     + (f'<div class="cm">{e(med)}</div>' if med else "") + "</div>")
    specs = f"<div class='specs'><div><b>COMÚN A TODOS</b>{e(comun)}</div></div>" if comun else ""
    foto_f = f'<div class="gph" style="background-image:url({img_rel})"></div>' if img_rel else ""
    cab = f"""<div class="ghead">{foto_f}<div class="info">
      <div class="lab">{e(fam['Código TB'])} · {len(mods)} {"modelo" if len(mods) == 1 else "modelos"}</div>
      <h2 class="h1">{e(fam['Nombre'])}</h2>
      <div class="sub">{e(fam['Subtítulo'])}</div>
      <p class="dsc">{e(fam['Descripción'])}</p>{specs}</div></div>"""
    con_texto = any((m.get("Nombre modelo") or m.get("Medida (texto)") or m.get("Ancho (mm)")) for m in mods) or not comun
    por_pag_1, por_pag = (12, 16) if con_texto else (16, 20)
    cuerpos, i, k = [], 0, 0
    while i < len(cards) or k == 0:
        n = por_pag_1 if k == 0 else por_pag
        tramo = cards[i:i + n]
        top = cab if k == 0 else f"""<div class="cont"><div class="lab">{e(fam['Código TB'])} · continuación</div><h2 class="h1">{e(fam['Nombre'])}</h2></div>"""
        cuerpos.append(f'{top}<div class="grid">{"".join(tramo)}</div>')
        i += n
        k += 1
    return cuerpos


def pagina_familia(fam, mods, cat, n_pag, total, img_rel, aviso_img, edicion, modo="pagina", cfg=None, aspecto=0.72, avisos=None):
    """Devuelve una lista de cuerpos de página (la primera con foto; las siguientes, continuación de la tabla).
    En modo 'media' devuelve un solo bloque para compartir página."""
    cfg = cfg or {}
    if sum(1 for m in mods if m.get("_img")) >= max(1, len(mods) // 4) and modo != "media":
        return paginas_grilla(fam, mods, img_rel, (cfg.get("col_modelo") or "").replace(" (MM)", "").capitalize(), avisos)
    filas = agrupar_tabla(mods)
    colores = []
    for m in mods:
        if m["Color"] not in colores:
            colores.append(m["Color"])
    niveles = sorted({m["Niveles"] for m in mods if m.get("Niveles")})
    mats = mods[0].get("Materiales") or ""
    prof = mods[0].get("Prof. de mueble (mm)") or ""
    hay_var = any(f["variante"] for f in filas)
    multi_niv = len(niveles) > 1 and not any("niveles" in str(f["medida_txt"]) for f in filas)
    cab, filas_html = tabla_familia(filas, cfg, multi_niv)
    marca = "<!--compacta-->" if len(filas) > 18 else ""

    sw = "".join(f'<span class="sw"><i style="background:{SWATCH.get(c, "#ADADA8")}"></i>{e(c)}</span>' for c in colores if c and c != "A definir")
    ej = mods[0]["Código TB"]
    cods_color = []
    for m in mods:
        suf = m["Código TB"].split("-")[-1]
        if m["Color"] and m["Color"] in SWATCH and (suf, m["Color"]) not in cods_color and len(suf) == 2 and suf.isalpha():
            cods_color.append((suf, m["Color"]))
    orden_cod = ["base"] + (["variante"] if hay_var else []) + (["niveles"] if multi_niv else []) + (["color"] if cods_color else [])
    nota = f"Código completo: {' + '.join(orden_cod)}. Ej.: <b>{e(ej)}</b>." if len(orden_cod) > 1 else ""
    if multi_niv:
        nota += " Niveles: " + ", ".join(f"{n}N" for n in niveles) + "."
    if cods_color:
        nota += " Colores: " + ", ".join(f"{s} {e(c.lower())}" for s, c in cods_color) + "."
    specs = []
    if mats:
        specs.append(f"<div><b>MATERIALES</b>{e(mats)}</div>")
    if prof:
        specs.append(f"<div><b>PROF. DE MUEBLE</b>{e(prof)} mm</div>")
    if sw:
        specs.append(f"<div><b>COLORES</b><span class='sws'>{sw}</span></div>")
    info = f"""<div class="info">
      <div class="lab">{e(fam['Código TB'])}</div>
      <h2 class="h1">{e(fam['Nombre'])}</h2>
      <div class="sub">{e(fam['Subtítulo'])}</div>
      <p class="dsc">{e(fam['Descripción'])}</p>
      <div class="specs">{''.join(specs)}</div>
    </div>"""
    horizontal = aspecto > 0.95
    tabla = lambda trs: f"{marca}<table><thead><tr>{cab}</tr></thead><tbody>{''.join(trs)}</tbody></table>"
    nota_html = f'<p class="fn">{nota}</p>' if nota else ""

    def foto_div(alto, ancho=None):
        # Sin foto aprobada no se imprime ningún recuadro ni "Foto en edición" (criterio del 10/12/2026):
        # la familia sale sin foto y queda anotada en faltantes.md.
        if not img_rel:
            return ""
        est = f"height:{alto}px" + (";background-size:contain;background-color:#FAFAF5" if horizontal else "")
        return f'<div class="ph" style="{est};background-image:url({img_rel})"></div>'

    def columnas(ancho):
        return f"{ancho}px 1fr" if img_rel else "1fr"

    if modo == "media":
        return f"""
  <div class="media" style="grid-template-columns:{'250px 1fr' if img_rel else '1fr'}">
    {foto_div(400)}
    <div class="info2">{info}{tabla([h for h, _ in filas_html])}{nota_html}</div>
  </div>"""

    UTIL = 1040 - 100          # alto útil entre logo y pie
    alto_filas = sum(a for _, a in filas_html)
    fijo_tabla = 30 + (40 if nota else 10) + 22
    min_foto = 240 if horizontal else 380
    hero_min = max(min_foto, 300)
    cuerpos = []
    if hero_min + fijo_tabla + alto_filas > UTIL and hero_min + fijo_tabla + alto_filas - UTIL <= 4 * 22 + 40 and horizontal:
        hero_min = 200
    elif hero_min + fijo_tabla + alto_filas > UTIL and hero_min + fijo_tabla + alto_filas - UTIL <= 4 * 22 and not horizontal:
        hero_min = 300
    if hero_min + fijo_tabla + alto_filas <= UTIL:
        libre = UTIL - fijo_tabla - alto_filas - 10
        if horizontal:
            ancho = 400
            alto_foto = max(min(min_foto, hero_min), min(round(ancho / aspecto) + 40, libre))
        else:
            alto_foto = max(min(380, hero_min), min(760, libre))
            ancho = max(300, min(400, round(alto_foto * 0.72)))
        cuerpos.append(f"""<div class="hero" style="grid-template-columns:{columnas(ancho)}">{foto_div(alto_foto)}{info}</div>
  {tabla([h for h, _ in filas_html])}{nota_html}""")
        return cuerpos
    # tabla larga: primera página con foto mínima, el resto en páginas de continuación
    cap, trs, usado, primera = UTIL - hero_min - fijo_tabla, [], 0, True
    restantes = list(filas_html)
    while restantes:
        h, a = restantes[0]
        if usado + a > cap and trs:
            ancho = 400 if horizontal else 300
            if primera:
                cuerpos.append(f"""<div class="hero" style="grid-template-columns:{columnas(ancho)}">{foto_div(hero_min)}{info}</div>
  {tabla(trs)}<p class="fn">Sigue en la página siguiente.</p>""")
            else:
                cuerpos.append(f"""<div class="cont"><div class="lab">{e(fam['Código TB'])} · continuación</div><h2 class="h1">{e(fam['Nombre'])}</h2></div>
  {tabla(trs)}<p class="fn">Sigue en la página siguiente.</p>""")
            primera, trs, usado, cap = False, [], 0, UTIL - 90 - fijo_tabla
            continue
        trs.append(h)
        usado += a
        restantes.pop(0)
    if primera:
        cuerpos.append(f"""<div class="hero" style="grid-template-columns:{columnas(300)}">{foto_div(hero_min)}{info}</div>{tabla(trs)}{nota_html}""")
    else:
        cuerpos.append(f"""<div class="cont"><div class="lab">{e(fam['Código TB'])} · continuación</div><h2 class="h1">{e(fam['Nombre'])}</h2></div>
  {tabla(trs)}{nota_html}""")
    return cuerpos


CSS_EXTRA = """
.logo{font-size:24px}.logobar{width:72px}
.page{padding:48px 56px 0}
.tr{top:48px;right:56px}
.foot{left:56px;right:56px;bottom:30px}
.cover{padding:0}
.cover .bg{position:absolute;inset:0;background-size:cover;background-position:center}
.cover .bg::after{content:"";position:absolute;inset:0;background:linear-gradient(rgba(28,28,28,.82) 0%,rgba(28,28,28,0) 24%,rgba(28,28,28,0) 48%,rgba(28,28,28,.88) 72%,#1C1C1C 92%)}
.cover .top{position:absolute;left:56px;right:56px;top:52px;z-index:2;display:flex;justify-content:space-between;align-items:flex-start}
.cover .top img{width:360px;display:block}
.cover .top .bar{width:110px;height:5px;background:#D16B21;margin-top:14px}
.cover .top .tr{position:static;color:#D2D1CA;padding-top:6px}
.cover .txt{position:absolute;left:56px;right:56px;bottom:110px;z-index:2}
.cover .title{font-size:54px;margin-top:0}
.cover .desc{max-width:500px;color:#F1F0E8}
.cover .foot{z-index:2}
.idx{display:grid;grid-template-columns:1fr 1fr;gap:6px 34px;margin-top:26px}
.idx .c{grid-column:1/-1;font-family:'IBM Plex Mono',monospace;font-size:9px;letter-spacing:1px;color:#D16B21;margin-top:12px;border-bottom:2px solid #1C1C1C;padding-bottom:5px;text-transform:uppercase}
.idx .r{display:flex;justify-content:space-between;gap:10px;font-size:10.5px;border-bottom:1px solid #DCDAD1;padding:4px 0;height:24px}
.idx .r span:first-child b{font-family:'IBM Plex Mono',monospace;font-size:8.5px;color:#66655F;font-weight:500;margin-right:8px}
.idx .r span:last-child{font-family:'IBM Plex Mono',monospace;font-size:9px;color:#66655F}
.howto{margin-top:18px;background:#1C1C1C;color:#FAFAF5;padding:16px 20px 18px;position:relative}
.howto::after{content:"";position:absolute;left:20px;bottom:0;width:110px;height:3px;background:#D16B21}
.howto .k{font-family:'IBM Plex Mono',monospace;font-size:20px;letter-spacing:.5px;margin-top:8px}
.howto .k span{color:#E8843C}
.howto .g{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-top:8px;font-family:'IBM Plex Mono',monospace;font-size:8px;color:#ADADA8;letter-spacing:.5px}
.hero{display:grid;gap:26px;margin-top:22px;align-items:start}
.ph{height:430px;background-size:cover;background-position:center;background-repeat:no-repeat;background-color:#F1F0E8}
.ph.vacia{display:flex;align-items:center;justify-content:center;border:1px dashed #ADADA8}
.info .h1{font-size:25px;line-height:1.12;margin-top:10px}
.sub{font-family:'IBM Plex Mono',monospace;font-size:9px;letter-spacing:1px;color:#66655F;text-transform:uppercase;margin-top:8px}
.dsc{font-size:11.5px;line-height:1.55;margin-top:14px;color:#252523}
.specs{margin-top:16px;border-top:2px solid #1C1C1C}
.specs>div{display:grid;grid-template-columns:96px 1fr;font-size:10px;padding:7px 0;border-bottom:1px solid #DCDAD1;line-height:1.5}
.specs b{font-family:'IBM Plex Mono',monospace;font-size:8px;letter-spacing:1px;color:#66655F;font-weight:500;padding-top:2px}
.sws{display:flex;flex-wrap:wrap;gap:4px 12px}
.sw{display:inline-flex;align-items:center;gap:5px}.sw i{width:11px;height:11px;border:1px solid #ADADA8;display:inline-block}
.fam table{margin-top:20px}
.fam td{height:22px}
.fam tr.grp td{font-family:'IBM Plex Mono',monospace;font-size:8px;letter-spacing:1px;color:#D16B21;text-transform:uppercase;height:26px;vertical-align:bottom;border-bottom:1px solid #1C1C1C}
.fam td .s{font-size:8px;color:#66655F;font-weight:400}
.fam td.med{white-space:normal;line-height:1.3;padding-top:3px;padding-bottom:3px}
.compacta td{height:19px;font-size:9.5px}
.back .title{font-size:44px;margin-top:300px}
.ghead{display:grid;grid-template-columns:230px 1fr;gap:22px;margin-top:20px;align-items:start}
.ghead .info .h1{font-size:24px}
.gph{height:170px;background-size:cover;background-position:center;background-color:#F1F0E8}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px 12px;margin-top:16px;align-items:start}
.card{border-top:2px solid #1C1C1C;padding-top:6px;overflow:hidden}
.ci{height:120px;background-size:contain;background-position:center;background-repeat:no-repeat;background-color:#FFFFFF;border:1px solid #DCDAD1}
.ci.vacia{display:flex;align-items:center;justify-content:center;font-family:'IBM Plex Mono',monospace;font-size:8px;color:#ADADA8}
.cc{font-family:'IBM Plex Mono',monospace;font-size:9px;font-weight:500;margin-top:6px;letter-spacing:.3px}
.cn{font-size:10px;font-weight:600;line-height:1.25;margin-top:2px}
.cd{font-size:8.5px;color:#66655F;line-height:1.3;margin-top:2px}
.cm{font-family:'IBM Plex Mono',monospace;font-size:8px;color:#66655F;margin-top:2px}
.pres .h1{font-size:34px;line-height:1.1;margin-top:10px;max-width:600px}
.pres .pl{margin-top:34px;max-width:600px;border-top:2px solid #1C1C1C}
.pres .pl p{font-size:13px;line-height:1.55;padding:12px 0;margin:0;border-bottom:1px solid #DCDAD1}
.pres .of{margin-top:30px;display:grid;gap:7px;font-family:'IBM Plex Mono',monospace;font-size:9px;letter-spacing:1px;color:#66655F;text-transform:uppercase}
.media{display:grid;grid-template-columns:250px 1fr;gap:24px;margin-top:20px;height:440px;overflow:hidden}
.media+.media{border-top:2px solid #1C1C1C;padding-top:20px;margin-top:22px;height:462px}
.media .h1{font-size:20px;margin-top:8px}
.media .dsc{font-size:10.5px;margin-top:8px;line-height:1.45}
.media .specs{margin-top:10px}.media .specs>div{padding:5px 0;font-size:9.5px}
.media table{margin-top:12px}.media td{height:20px;font-size:9.5px}.media th{font-size:7px}
.media .fn{margin-top:8px;font-size:8px}
.media .ph{background-size:contain;background-color:#FAFAF5}
.cont{margin-top:26px}.cont .h1{font-size:22px;margin-top:8px}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--titulo", default="Herrajes para cocina y vestidor")
    ap.add_argument("--bajada", default="Despenseros, columnas extraíbles, especieros, esquineros, alacenas y accesorios de vestidor. Medidas para mueble de 150 a 1000 mm.")
    ap.add_argument("--edicion", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--portada", default="", help="código TB de la familia cuya foto va en la portada")
    ap.add_argument("--portada-img", default="", help="foto ambientada para la portada (ruta dentro de la carpeta del proveedor)")
    ap.add_argument("--compacto", action="store_true", help="junta 2 familias chicas de la misma categoría en una página")
    ap.add_argument("--cierre", default="Contanos tu obra: qué productos, cuántas unidades y para cuándo. Precio, plazo de entrega y medidas especiales se definen en cada cotización.",
                    help="texto de la contratapa, debajo de «Pedí tu cotización»")
    ap.add_argument("--borrador", action="store_true",
                    help="genera el PDF aunque haya fotos pendientes (solo para revisar; no se entrega)")
    a = ap.parse_args()

    carpeta = os.path.abspath(a.carpeta)
    nombre = os.path.basename(carpeta)
    xlsx = os.path.join(carpeta, f"TB-catalogo-{nombre}.xlsx")
    wb = load_workbook(xlsx, data_only=True)
    familias = [f for f in leer_hoja(wb, "Familias") if str(f.get("Activa", "Sí")).strip().lower() != "no"]
    modelos = [m for m in leer_hoja(wb, "Modelos") if str(m.get("Activo", "Sí")).strip().lower() != "no"]
    imagenes = {i["Bloque"]: i for i in leer_hoja(wb, "Imagenes")}
    dudas = [d for d in leer_hoja(wb, "Dudas") if str(d.get("Estado", "")).lower() != "cerrada"]
    marca = json.load(open(os.path.join(MARCA, "marca.json"), encoding="utf-8"))

    for w in (a.salida, a.titulo):
        if nombre.split("-")[0].lower() in w.lower():
            sys.exit(f"ERROR: '{w}' contiene el nombre del proveedor. Elegí otro nombre.")

    PROC, RAIZ = rutas.procesamiento(), rutas.raiz()
    out = os.path.join(PROC, "_figma", a.salida)
    os.makedirs(os.path.join(RAIZ, "ENTREGABLES"), exist_ok=True)
    os.makedirs(out, exist_ok=True)
    for sub in ("img", "fuentes"):
        shutil.rmtree(os.path.join(out, sub), ignore_errors=True)
    shutil.copytree(os.path.join(MARCA, "fuentes"), os.path.join(out, "fuentes"), ignore=shutil.ignore_patterns("*.txt"))

    cats_orden = OrderedDict()
    sys.path.insert(0, AQUI)
    from armar_excel import cargar_familias
    fams_json = cargar_familias(carpeta)
    cats = fams_json["categorias"]
    for f in sorted(familias, key=lambda f: (cats[f["Código TB"].split("-")[2][:2]]["orden"], f["Código TB"])):
        cats_orden.setdefault(f["Código TB"].split("-")[2][:2], []).append(f)

    faltan, avisos = [], []
    paginas_fam = []
    orden = []
    for lst in cats_orden.values():
        for f in lst:
            if any(m["Familia"] == f["Código TB"] for m in modelos):
                orden.append(f)
            else:
                avisos.append(f"{f['Código TB']}: no tiene modelos activos; no sale en el catálogo.")
    mods_de = {f["Código TB"]: [m for m in modelos if m["Familia"] == f["Código TB"]] for f in orden}
    plan = planificar_paginas(orden, mods_de, a.compacto)
    paginas_idx = paginar_indice(orden, cats)
    n_idx = len(paginas_idx)
    cfg_de = {f["tb"]: f for f in fams_json["familias"]}
    aspecto_de = {}
    indice = []
    portada_img = ""
    rel_de = {}
    for fam in orden:
        cod = fam["Código TB"]
        bloque = fam.get("Foto (bloque)")
        im = imagenes.get(bloque, {})
        estado = (im.get("Estado") or "Usar").strip()
        editado = (im.get("Archivo editado") or "").strip()
        origen = None
        if editado:
            origen = os.path.join(carpeta, editado) if not os.path.isabs(editado) else editado
            if not os.path.exists(origen):
                faltan.append(f"{cod}: el archivo editado '{editado}' no existe.")
                origen = None
        elif estado in ("Editar", "Descartar"):
            faltan.append(f"{cod}: la foto {bloque} está marcada '{estado}' ({im.get('Motivo') or ''}). La familia sale sin foto.")
        else:
            origen = os.path.join(carpeta, im.get("Foto principal") or f"imagenes/02-fotos-principales/{bloque}-principal.jpg")
            if estado == "Revisar":
                avisos.append(f"{cod}: foto {bloque} para revisar: {im.get('Motivo') or ''}.")
        rel = ""
        if origen and os.path.exists(origen):
            rel = f"img/{cod}.jpg"
            preparar_imagen(origen, os.path.join(out, rel))
            aspecto_de[cod] = aspecto(os.path.join(out, rel))
            if cod == a.portada:
                portada_img = "img/portada.jpg"
                preparar_imagen(origen, os.path.join(out, portada_img), lado=2400)
        rel_de[cod] = rel
        for m in mods_de[cod]:
            fm = (m.get("Foto modelo") or "").strip()
            if fm and os.path.exists(os.path.join(carpeta, fm)):
                m["_img"] = f"img/m/{m['Código TB']}.jpg"
                preparar_imagen(os.path.join(carpeta, fm), os.path.join(out, m["_img"]), lado=600)
    bloques_pag = []  # (cat, cuerpo, clase, familias que empiezan acá)
    for fams_pag in plan:
        cat = cats[fams_pag[0]["Código TB"].split("-")[2][:2]]
        if len(fams_pag) == 1:
            fam = fams_pag[0]
            c = fam["Código TB"]
            cuerpos = pagina_familia(fam, mods_de[c], cat, 0, 0, rel_de[c], "", a.edicion,
                                     cfg=cfg_de.get(c, {}), aspecto=aspecto_de.get(c, 0.72), avisos=avisos)
            for n, cu in enumerate(cuerpos):
                bloques_pag.append((cat, cu, "", [fam] if n == 0 else []))
        else:
            cuerpo = "".join(pagina_familia(f, mods_de[f["Código TB"]], cat, 0, 0, rel_de[f["Código TB"]], "", a.edicion, modo="media",
                                            cfg=cfg_de.get(f["Código TB"], {}), aspecto=aspecto_de.get(f["Código TB"], 0.72))
                             for f in fams_pag)
            bloques_pag.append((cat, cuerpo, "doble", fams_pag))
    # portada + presentación + índice + familias + contratapa
    total = len(bloques_pag) + n_idx + 3
    for k, (cat, cuerpo, clase, fams_ini) in enumerate(bloques_pag):
        n_pag = k + 3 + n_idx
        for fam in fams_ini:
            indice.append((fam["Código TB"].split("-")[2][:2], fam["Código TB"], fam["Nombre"], fam["Subtítulo"], n_pag))
        paginas_fam.append(pagina(cat, n_pag, total, a.edicion, cuerpo, (clase + (" compacta" if "<!--compacta-->" in cuerpo else "")).strip()))

    if a.portada_img:
        portada_img = "img/portada.jpg"
        preparar_imagen(os.path.join(carpeta, a.portada_img), os.path.join(out, portada_img), lado=2400)
    if not portada_img and paginas_fam:
        avisos.append("Portada sin foto: pasá --portada con un código TB que tenga foto aprobada.")

    css = open(os.path.join(MARCA, "estilos-base.css"), encoding="utf-8").read() + CSS_EXTRA
    emp = marca["empresa"]
    ciudades = " · ".join(emp["ciudades"])
    # modelos que de verdad salen: en las grillas, solo los que tienen foto
    n_visibles = 0
    for f in orden:
        ms = mods_de[f["Código TB"]]
        con_foto = sum(1 for m in ms if m.get("_img"))
        n_visibles += con_foto if con_foto >= max(1, len(ms) // 4) else len(ms)

    shutil.copy(os.path.join(MARCA, "logo", "logo-principal-hueso.svg"), os.path.join(out, "img", "logo-hueso.svg"))
    portada = f"""
<section class="page dark cover">
  {f'<div class="bg" style="background-image:url({portada_img})"></div>' if portada_img else ''}
  <div class="top"><div><img src="img/logo-hueso.svg" alt="TECNO.BUILD"><div class="bar"></div></div>
    <div class="tr">CATÁLOGO {e(a.edicion)}<br>{len(orden)} FAMILIAS · {n_visibles} MODELOS</div></div>
  <div class="txt"><div class="title">{e(a.titulo)}<span class="d">.</span></div>
  <p class="desc">{e(a.bajada)}</p></div>
  <div class="foot"><div><b>{e(emp['nombre'])}</b> {e(emp['grupo'])}<br>{e(ciudades)}</div><div class="n">01 / {total:02d}</div></div>
</section>"""

    num = {cod: p for _, cod, _, _, p in indice}
    colores_usados = OrderedDict()
    for m in modelos:
        suf = m["Código TB"].split("-")[-1]
        if m["Color"] in fams_json["colores"] and fams_json["colores"][m["Color"]] == suf:
            colores_usados[suf] = m["Color"]
    por_modelo = any(f.get("foto") for f in fams_json["familias"])
    if por_modelo:
        ej = modelos[0]["Código TB"].split("-")
        howto = f"""<div class="howto"><div class="lab">Cómo leer el código</div>
    <div class="k">{e(ej[0])}-{e(ej[1])}<span>-</span>{e(ej[2])}<span>-</span>{e(ej[3])}</div>
    <div class="g" style="grid-template-columns:repeat(3,1fr)"><div>{e(ej[0])}-{e(ej[1])} · PROVEEDOR</div><div>{e(ej[2])} · FAMILIA</div><div>{e(ej[3])} · MODELO</div></div>
    <div class="g" style="margin-top:10px;grid-template-columns:1fr">CADA FAMILIA AGRUPA MODELOS DEL MISMO TIPO. MÁS MODELOS Y MEDIDAS A PEDIDO.</div>
  </div>"""
    else:
        howto = f"""<div class="howto"><div class="lab">Cómo leer el código</div>
    <div class="k">TB-HN-DE01<span>-</span>30<span>-</span>5N<span>-</span>GR</div>
    <div class="g"><div>FAMILIA</div><div>MUEBLE EN CM</div><div>NIVELES</div><div>COLOR</div><div></div></div>
    <div class="g" style="margin-top:10px;grid-template-columns:repeat(4,1fr)">{''.join(f'<div>{e(s)} · {e(c).upper()}</div>' for s, c in colores_usados.items())}</div>
    <div class="g" style="margin-top:10px;grid-template-columns:1fr">ALGUNAS FAMILIAS SUMAN UNA LETRA DE VARIANTE ANTES DEL COLOR (A, B, C…). CADA PÁGINA LO ACLARA.</div>
  </div>"""
    idx = ""
    for k, bloques_pag in enumerate(paginas_idx):
        filas_idx = []
        for c, fams_c, cont in bloques_pag:
            pref = cats[c]["linea"] + " · " if cats[c]["linea"] != cats[c]["nombre"] else ""
            filas_idx.append(f'<div class="c">{e(pref)}{e(cats[c]["nombre"])}{" (cont.)" if cont else ""}</div>')
            for f in fams_c:
                filas_idx.append(f'<div class="r"><span><b>{e(f["Código TB"])}</b>{e(f["Nombre"])}</span><span>{num.get(f["Código TB"], 0):02d}</span></div>')
        idx += f"""
<section class="page">
  <div class="logo">TECNO<span class="d">.</span>BUILD</div><div class="logobar"></div>
  <div class="tr">CATÁLOGO {e(a.edicion)}<br>ÍNDICE{f" {k + 1}/{n_idx}" if n_idx > 1 else ""}</div>
  {'<div class="lab" style="margin-top:34px">Índice</div><div class="h1">Productos</div>' + howto if k == 0 else '<div style="height:20px"></div>'}
  <div class="idx">{''.join(filas_idx)}</div>
  <div class="foot"><div><b>TECNO.BUILD</b> · Medidas en milímetros.</div><div class="n">{k + 3:02d} / {total:02d}</div></div>
</section>"""

    # Página 2: quiénes somos. Solo hechos confirmados (marca.json ← references/empresa.md de tecnobuild-base).
    presentacion = f"""
<section class="page pres">
  <div class="logo">TECNO<span class="d">.</span>BUILD</div><div class="logobar"></div>
  <div class="tr">CATÁLOGO {e(a.edicion)}<br>QUIÉNES SOMOS</div>
  <div class="lab" style="margin-top:34px">Quiénes somos</div>
  <div class="h1">Terminaciones de obra, directo de fábrica<span class="d">.</span></div>
  <div class="pl">{''.join(f'<p>{e(t)}</p>' for t in emp.get('presentacion', []))}</div>
  <div class="of">{''.join(f'<div>{e(o)}</div>' for o in emp.get('oficinas', []))}</div>
  <div class="foot"><div><b>{e(emp['nombre'])}</b> {e(emp['grupo'])}</div><div class="n">02 / {total:02d}</div></div>
</section>"""

    contacto = [emp["email"]] + [x for x in (emp.get("whatsapp"), emp.get("web")) if x]
    contratapa = f"""
<section class="page dark back">
  <div class="logo">TECNO<span class="d">.</span>BUILD</div><div class="logobar"></div>
  <div class="title">Pedí tu cotización<span class="d">.</span></div>
  <p class="desc">{e(a.cierre)}</p>
  <div class="bul" style="margin-top:28px">{''.join(f'<div>{e(x)}</div>' for x in contacto)}<div>{e(ciudades)}</div></div>
  <div class="foot"><div><b>{e(emp['nombre'])}</b> {e(emp['grupo'])}</div><div class="n">{total:02d} / {total:02d}</div></div>
</section>"""

    doc = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>TECNO.BUILD · {e(a.titulo)} · {e(a.edicion)}</title>
<style>{css}</style></head><body>{portada}{presentacion}{idx}{''.join(paginas_fam)}{contratapa}</body></html>"""

    # ---- control de marca ----
    palabras, cods = prohibidos(carpeta, modelos)
    texto_plano = doc.lower()
    visible = re.sub(r"<[^>]+>", " ", doc).lower()
    todo = doc.lower()
    hallados = [p for p in palabras if re.search(r"(?<![a-záéíóúñ])" + re.escape(p.lower()) + r"(?![a-záéíóúñ])", todo)]
    hallados += [c for c in cods if re.search(r"(?<![a-z0-9])" + re.escape(c.lower()) + r"(?![a-z0-9])", texto_plano)]
    if hallados:
        sys.exit("ERROR control de marca: aparece " + ", ".join(sorted(set(hallados))) + ". No se generó el PDF.")

    def escribir_faltantes():
        with open(os.path.join(out, "faltantes.md"), "w", encoding="utf-8") as fh:
            fh.write(f"# Faltantes · {a.salida}\n\n")
            fh.write("## Fotos que faltan\n" + ("".join(f"- {x}\n" for x in faltan) or "- Ninguna\n"))
            fh.write("\n## Avisos\n" + ("".join(f"- {x}\n" for x in avisos) or "- Ninguno\n"))
            fh.write(f"\n## Dudas abiertas con el proveedor ({len(dudas)})\nVer hoja Dudas del Excel maestro.\n")

    base = f"TECNOBUILD-{a.salida}"
    ruta_html = os.path.join(out, base + ".html")
    open(ruta_html, "w", encoding="utf-8").write(doc)
    # No se entrega un catálogo con fotos pendientes (criterio del 10/12/2026).
    if faltan and not a.borrador:
        escribir_faltantes()
        sys.exit(f"ERROR: hay {len(faltan)} foto(s) pendientes (ver {os.path.join(out, 'faltantes.md')}). "
                 "No se generó el PDF. Para revisar igual, agregá --borrador.")
    ruta_pdf = os.path.join(RAIZ, "ENTREGABLES", base + ".pdf")
    if os.path.exists(CHROME):
        # Chrome a veces sale con código != 0 al cerrarse aunque el PDF quedó bien: se valida el archivo.
        if os.path.exists(ruta_pdf):
            os.remove(ruta_pdf)
        import tempfile
        perfil = tempfile.mkdtemp(prefix="tb-chrome-")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                        f"--user-data-dir={perfil}", f"--print-to-pdf={ruta_pdf}", "file://" + ruta_html],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
        shutil.rmtree(perfil, ignore_errors=True)
        if not os.path.exists(ruta_pdf) or os.path.getsize(ruta_pdf) < 10000:
            sys.exit("ERROR: Chrome no generó el PDF. Abrí el HTML en Chrome e imprimí como PDF (A4, sin márgenes, gráficos de fondo).")
    else:
        avisos.append("No encontré Google Chrome: abrí el HTML en Chrome e imprimí como PDF (A4, sin márgenes, con gráficos de fondo).")

    escribir_faltantes()
    print(f"OK {ruta_pdf if os.path.exists(ruta_pdf) else ruta_html}" + (" (BORRADOR: tiene fotos pendientes)" if faltan else ""))
    print(f"   páginas: {total} · familias: {len(orden)} · modelos en el PDF: {n_visibles} de {len(modelos)} activos")
    print(f"   fotos faltantes: {len(faltan)} · avisos: {len(avisos)} · dudas abiertas: {len(dudas)}")


if __name__ == "__main__":
    main()
