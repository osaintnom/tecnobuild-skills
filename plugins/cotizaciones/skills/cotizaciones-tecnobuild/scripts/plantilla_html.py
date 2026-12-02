"""Arma el HTML de la cotización con la estética de TECNO.BUILD.

Todo el contenido sale de los datos leídos del Excel. Lo que falta se
muestra como 'A definir'. No hay textos inventados: los únicos textos
fijos son rótulos y aclaraciones aprobados en las cotizaciones 0016 y 0018.
"""
import base64
import html
import json
import os
import re
from decimal import Decimal

AQUI = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(AQUI, "..", "assets"))
MARCA = json.load(open(os.path.join(ASSETS, "marca.json"), encoding="utf-8"))

FILAS_CON_TOTAL = {True: 8, False: 10}      # filas de tabla en la página que lleva el total (con/sin planos)
FILAS_CONTINUACION = {True: 13, False: 17}
FICHAS_POR_PAGINA = 3
MAX_ITEMS_FICHAS = 0  # 0 = siempre tabla (decisión 18.11.2026: todo en modo tabla)
PLANOS_POR_ANEXO = 8

E = html.escape
AD = '<span class="ad">A DEFINIR</span>'


def plata(x, dec=2):
    if x is None:
        return None
    q = Decimal(1) if dec == 0 else Decimal("0.01")
    s = f"{Decimal(x).quantize(q):,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def usd(x):
    if x is None:
        return None
    s = plata(x)
    return s[:-3] if s.endswith(",00") else s


def signo(x):
    s = plata(abs(x))
    return ("+" if x >= 0 else "−") + s


def img_data(ruta):
    with open(ruta, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


def logo():
    return '<div class="logo">TECNO<span class="d">.</span>BUILD</div><div class="logobar"></div>'


def pie(cot, n, total):
    emp = MARCA["empresa"]
    contacto = " · ".join(E(x) for x in [cot.get("email"), cot.get("telefono")] if x) or E(emp["email"])
    return (f'<div class="foot"><div><b>{E(emp["nombre"])}</b> {E(emp["grupo"])} · {contacto}<br>{" · ".join(emp["ciudades"])}</div>'
            f'<div class="n">{n} / {total}</div></div>')


def numero(cot):
    n = cot.get("numero") or "A DEFINIR"
    return n + (f"-{cot['version']}" if cot.get("version") else "")


def lugar_partes(lugar):
    a, _, b = (lugar or "").partition("·")
    return a.strip(), b.strip()


def texto_flete_instalacion(cond, con_lugar=True):
    base, _ = lugar_partes(cond["lugar"])
    flete = (f"Incluye flete hasta obra en destino{', ' + base if (base and con_lugar) else ''}."
             if cond["flete"] == "Sí" else "No incluye flete.")
    inst = "Incluye instalación." if cond["instalacion"] == "Sí" else "No incluye instalación."
    return flete, inst


def tc_texto(cot):
    if not cot.get("tipo_cambio"):
        return None
    t = f"Tipo de cambio: ARS {plata(cot['tipo_cambio'], 0)} por USD"
    return t + (f" al {cot['fecha_tipo_cambio']}" if cot.get("fecha_tipo_cambio") else "")


# ---------------------------------------------------------------- portada
def portada(d):
    cot, ops, cond = d["cotizacion"], d["opciones"], d["condiciones"]
    titulo = E(cot["titulo_portada"]) if cot.get("titulo_portada") else f'Cotización<br>para {E(cot.get("cliente") or "A definir")}<span class="d">.</span>'
    rotulo = " · ".join(E(x) for x in [cot.get("categoria"), cot.get("obra")] if x)
    if len(ops) == 1:
        o = ops[0]
        resumen = " · ".join(f'{E(it["codigo"] or it["nombre"] or "")} × {it["cantidad"] or "?"}' for it in o["items"]) if len(o["items"]) <= 6 else f'{len(o["items"])} ítems'
        monto = f'<div class="c">USD</div><div class="b">{usd(o["total"])}</div>' if o["total"] is not None else f'<div class="c">USD</div><div class="b">{AD}</div>'
        ars = f'<div class="a">ARS {plata(o["total_ars"], 0)}</div>' if o.get("total_ars") is not None else ""
        bloque = (f'<div class="one"><div><div class="k">TOTAL</div><div class="t">{E(o["nombre"] or "")}</div><div class="s">{resumen}</div></div>'
                  f'<div class="rt">{monto}{ars}</div></div>')
    else:
        cards = ""
        for o in ops:
            monto = f'<div class="b">{usd(o["total"])}</div>' if o["total"] is not None else f'<div class="b">{AD}</div>'
            ars = f'<div class="a">ARS {plata(o["total_ars"], 0)}</div>' if o.get("total_ars") is not None else ""
            cards += f'<div class="opt"><div class="k">OPCIÓN {o["n"]:02d}</div><div class="t">{E(o["nombre"] or "")}</div><div class="c">USD</div>{monto}{ars}</div>'
        cols = min(len(ops), 3)
        bloque = f'<div class="opts" style="grid-template-columns:repeat({cols},1fr)">{cards}</div>'
    n_prod = max(len(o["items"]) for o in ops)
    n_uni = max(sum(it["cantidad"] or 0 for it in o["items"]) for o in ops)
    partes = [f"VALORES {cond['iva'].upper()}", "REDONDEADOS A UNIDADES"]
    if cot.get("tipo_cambio"):
        partes.append(f"TIPO DE CAMBIO ARS {plata(cot['tipo_cambio'], 0)} POR USD" + (f" AL {cot['fecha_tipo_cambio']}" if cot.get("fecha_tipo_cambio") else ""))
    partes += [f"{n_prod} PRODUCTOS" if n_prod != 1 else "1 PRODUCTO", f"{n_uni} UNIDADES"]
    flete, inst = texto_flete_instalacion(cond)
    bul = "".join(f"<div>{E(x)}</div>" for x in [flete, inst, cond["medidas"]])
    lugar_a, lugar_b = lugar_partes(cond["lugar"])
    etapas = cond.get("etapas") or []
    def dias(t):
        m = re.search(r"\d+", t or "")
        return int(m.group()) if m else 1
    tl = ""
    if etapas:
        fr = " ".join(f"{dias(e['duracion'])}fr" for e in etapas)
        tl = f'<div class="tl" style="grid-template-columns:{fr}">' + "".join(
            f'<div class="st"><div class="d">{E(e["duracion"])}</div><div class="l">{E(e["nombre"])}</div></div>' for e in etapas) + "</div>"
    monto_ant = cond["anticipo_monto"]
    return f'''<section class="page dark">{logo()}<div class="tr">Cotización N° {E(numero(cot))}<br>{E(cot.get("fecha") or "A definir")}</div>
<div class="lab" style="margin-top:70px">{rotulo}</div>
<div class="title">{titulo}</div>
<div class="desc">{E(cot.get("descripcion_portada") or "")}</div>
{bloque}
<div class="note">{" · ".join(partes)}</div>
<div class="bul">{bul}</div>
<div class="ant"><div class="h">ANTICIPO</div><div class="g"><div><div class="t">Plazos del anticipo</div><div class="v">{E(cond["anticipo_plazo"])}</div></div><div><div class="t">Monto del anticipo</div><div class="v big">{E(monto_ant)}</div></div></div></div>
<div class="cnd"><div><div class="k">PLAZO DE ENTREGA</div><div class="cv">{E(cond["plazo_total"])}</div><div class="cs">De punta a punta</div></div><div><div class="k">LUGAR DE ENTREGA</div><div class="cv">{E(lugar_a)}</div><div class="cs">{E(lugar_b.capitalize())}</div></div><div><div class="k">VALIDEZ</div><div class="cv">{E(cond["validez"])}</div></div></div>
{tl}
@@PIE@@</section>'''


# ---------------------------------------------------------------- opciones
def bloque_total(d, o):
    cot = d["cotizacion"]
    por_item = cot["mostrar_precios"] == "Por ítem"
    lab = f'Total{" opción " + format(o["n"], "02d") if len(d["opciones"]) > 1 else ""} · neto sin IVA'
    if d["condiciones"]["flete"] == "Sí":
        lab += " · flete a obra incluido"
    izq = ["Suma de la columna Total USD, redondeada a unidades" if por_item else
           f"Precio global por las {sum(it['cantidad'] or 0 for it in o['items'])} unidades"]
    if tc_texto(cot):
        izq.append(tc_texto(cot))
    if o["total"] is None:
        der = f'<div class="u"><span class="c">USD </span>{AD}</div>'
    else:
        sb = ""
        if por_item or o["redondeo"]:
            sb = f'<div class="sb">Subtotal USD {plata(o["subtotal"])}<br>Redondeo a unidades {signo(o["redondeo"])}</div>'
        ars = f'<div class="ar"><span class="c">ARS </span>{plata(o["total_ars"], 0)}</div>' if o.get("total_ars") is not None else ""
        der = f'{sb}<div class="u"><span class="c">USD </span>{usd(o["total"])}</div>{ars}'
    return (f'<div class="tot"><div class="lab">{E(lab)}</div><div class="tg"><div class="l">{"<br>".join(E(x) for x in izq)}</div>'
            f'<div class="rt">{der}</div></div></div>')


def bloque_incluye(o):
    if not o["incluye"]:
        return ""
    cel = "".join(f'<div><div class="n">{i + 1:02d}</div><div class="t">{E(x["titulo"])}</div><div class="d">{E(x["descripcion"] or "")}</div></div>'
                  for i, x in enumerate(o["incluye"]))
    return f'<div class="lab" style="margin-top:14px">Qué incluye</div><div class="inc">{cel}</div>'


def encabezado_opcion(d, o, cont=False):
    cot, cond = d["cotizacion"], d["condiciones"]
    multi = len(d["opciones"]) > 1
    sufijo = f"Opción {o['n']}" if multi else "Detalle"
    flete, inst = texto_flete_instalacion(cond)
    lab = (f"Opción {o['n']:02d}" if multi else (cot.get("categoria") or "Detalle")) + (" · continuación" if cont else "")
    cab = f'{logo()}<div class="tr">Cotización {E(numero(cot))} · {E(cot.get("cliente") or "")}<br>{E(cot.get("fecha") or "")} · {sufijo}</div>'
    if cont:
        return cab + f'<div class="lab" style="margin-top:34px">{E(lab)}</div><div class="h1" style="font-size:22px">{E(o["nombre"] or "")}</div><div style="height:12px"></div>'
    acl = f"{flete} {inst} Medidas en centímetros, establecidas en los planos del proyecto."
    if o.get("aclaracion"):
        acl += " " + o["aclaracion"]
    mat = f'<div class="mat"><b>MATERIAL</b>{E(o["material"])}</div>' if o.get("material") else ""
    return (cab + f'<div class="lab" style="margin-top:34px">{E(lab)}</div><div class="h1">{E(o["nombre"] or "")}</div>'
            f'{mat}<div class="mat2">{E(acl)}</div>')


def tabla(d, o, items, con_planos, grande=False):
    por_item = d["cotizacion"]["mostrar_precios"] == "Por ítem"
    ancho_plano = (25 if grande else 17) if con_planos else 0
    ancho_prod = 100 - 7 - (31 if por_item else 0) - ancho_plano
    th = ((f'<th style="width:{ancho_plano}%">PLANO</th>' if con_planos else "") +
          f'<th style="width:{ancho_prod}%">PRODUCTO · MEDIDAS (CM)</th><th class="r" style="width:7%">CANT.</th>' +
          ('<th class="r" style="width:14%">UNIT. USD</th><th class="r" style="width:17%">TOTAL USD</th>' if por_item else ""))
    filas = ""
    for it in items:
        thumb = ""
        if con_planos:
            thumb = (f'<td class="thc"><div class="thb"><img src="{img_data(it["imagen"])}"></div></td>' if it.get("imagen")
                     else '<td class="thc"><div class="thb"></div></td>')
        ub = f'<span class="s">{E(it["ubicacion"])}</span>' if it.get("ubicacion") else ""
        cod = f'<span style="color:#A9520F;font-family:\'IBM Plex Mono\';font-size:8px;margin-right:6px">{E(it["codigo"])}</span>' if it.get("codigo") else ""
        precio = ""
        if por_item:
            precio = (f'<td class="r">{plata(it["precio"]) if it["precio"] is not None else AD}</td>'
                      f'<td class="r tb">{plata(it["total"]) if it.get("total") is not None else AD}</td>')
        esp = ""
        if it["especificaciones"]:
            esp = '<div class="esp">' + "<br>".join(E(x) for x in it["especificaciones"]) + "</div>"
        filas += (f'<tr class="pr{" big" if grande else ""}">{thumb}<td><div class="pn">{cod}{E(it["nombre"] or "")}{ub}</div><div class="med">{E(it["medidas"]) if it["medidas"] else AD}</div>{esp}</td>'
                  f'<td class="r">{it["cantidad"] if it["cantidad"] is not None else AD}</td>{precio}</tr>')
    return f"<table><thead><tr>{th}</tr></thead><tbody>{filas}</tbody></table>"


def ficha(d, it):
    por_item = d["cotizacion"]["mostrar_precios"] == "Por ítem"
    dib = f'<div class="dw"><img src="{img_data(it["imagen"])}"></div>' if it.get("imagen") else '<div class="dw"></div>'
    kv = [("Medidas (cm)", E(it["medidas"]) if it["medidas"] else AD),
          ("Cantidad", f'<span class="q">{it["cantidad"]} u.</span>' if it["cantidad"] is not None else AD)]
    libres = []
    for linea in it["especificaciones"]:
        k, sep, v = linea.partition(":")
        if sep and len(k) <= 22:
            kv.append((k.strip(), E(v.strip())))
        else:
            libres.append(E(linea))
    if libres:
        kv.append(("Especificaciones", "<br>".join(libres)))
    if por_item:
        kv.append(("Precio unit. USD", plata(it["precio"]) if it["precio"] is not None else AD))
        kv.append(("Total USD", f'<b>{plata(it["total"])}</b>' if it.get("total") is not None else AD))
    kvh = "".join(f'<div class="k">{E(k)}</div><div>{v}</div>' for k, v in kv)
    tag = f'ÍTEM {E(str(it["item"] or "")).zfill(2)}' + (f' · {E(it["codigo"])}' if it.get("codigo") else "")
    ub = f'<div class="ub">{E(it["ubicacion"])}</div>' if it.get("ubicacion") else ""
    return f'<div class="it">{dib}<div><span class="cd">{tag}</span><div class="nm">{E(it["nombre"] or "")}</div>{ub}<div class="kv">{kvh}</div></div></div>'


def paginas_opcion(d, o):
    items = o["items"]
    con_planos = any(it.get("imagen") for it in items)
    fin = bloque_total(d, o) + bloque_incluye(o)
    paginas = []
    if 0 < len(items) <= MAX_ITEMS_FICHAS:
        grupos = [items[i:i + FICHAS_POR_PAGINA] for i in range(0, len(items), FICHAS_POR_PAGINA)]
        for gi, g in enumerate(grupos):
            ultimo = gi == len(grupos) - 1
            cuerpo = encabezado_opcion(d, o, cont=gi > 0) + "".join(ficha(d, it) for it in g) + (fin if ultimo else "")
            paginas.append(f'<section class="page">{cuerpo}@@PIE@@</section>')
        return paginas
    grande = con_planos and len(items) <= 4
    con_total, cont = FILAS_CON_TOTAL[con_planos], FILAS_CONTINUACION[con_planos]
    if any(it["especificaciones"] for it in items):
        con_total, cont = max(3, con_total - 3), max(5, cont - 4)
    if grande:
        con_total = 4
    n_items = len(items)
    if n_items <= con_total:
        trozos = [list(items)]
    else:
        k = 2
        while (k - 1) * cont + con_total < n_items:
            k += 1
        por_pag = -(-n_items // k)  # repartir parejo
        while n_items - por_pag * (k - 1) > con_total:
            por_pag += 1
        por_pag = min(por_pag, cont)
        trozos = [items[i * por_pag:(i + 1) * por_pag] for i in range(k - 1)]
        trozos.append(items[(k - 1) * por_pag:])
    for ti, t in enumerate(trozos):
        ultimo = ti == len(trozos) - 1
        cuerpo = encabezado_opcion(d, o, cont=ti > 0) + tabla(d, o, t, con_planos, grande) + (fin if ultimo else "")
        paginas.append(f'<section class="page">{cuerpo}@@PIE@@</section>')
    return paginas


def paginas_anexo(d):
    vistos, planos = set(), []
    for o in d["opciones"]:
        for it in o["items"]:
            if not it.get("imagen"):
                continue
            clave = (it["plano_archivo"], it["plano_pagina"], it["plano_recorte"])
            if clave in vistos:
                continue
            vistos.add(clave)
            planos.append(it)
    if not planos:
        return []
    cot = d["cotizacion"]
    pags = []
    for i in range(0, len(planos), PLANOS_POR_ANEXO):
        celdas = "".join(
            f'<div class="c"><div class="im"><img src="{img_data(it["imagen"])}"></div><div class="cap"><div>'
            f'<span class="cd">{E(it["codigo"] or str(it["item"] or "")).zfill(2)}</span><span class="nm">{E(it["nombre"] or "")}</span></div>'
            f'<div class="md">{E(it["medidas"] or "")} cm · <span class="q">{it["cantidad"] or "?"} u.</span></div></div></div>'
            for it in planos[i:i + PLANOS_POR_ANEXO])
        alcance = "vale para todas las opciones" if len(d["opciones"]) > 1 else "planos del proyecto"
        pags.append(f'''<section class="page">{logo()}<div class="tr">Cotización {E(numero(cot))} · {E(cot.get("cliente") or "")}<br>{E(cot.get("fecha") or "")} · Anexo</div>
<div class="lab" style="margin-top:34px">Anexo · {alcance}</div><div class="h1">Planos de referencia</div>
<div class="mat2" style="margin-top:6px">Vista principal de cada plano del proyecto. Medidas en centímetros. El detalle completo está en los planos originales.</div>
<div class="ax">{celdas}</div>@@PIE@@</section>''')
    return pags


def documento(d):
    pags = [portada(d)]
    for o in d["opciones"]:
        pags += paginas_opcion(d, o)
    if d["cotizacion"]["anexo_planos"]:
        pags += paginas_anexo(d)
    total = len(pags)
    cuerpo = "".join(p.replace("@@PIE@@", pie(d["cotizacion"], i + 1, total)) for i, p in enumerate(pags))
    css = open(os.path.join(ASSETS, "estilos.css"), encoding="utf-8").read()
    titulo = f"Cotización {numero(d['cotizacion'])} · {d['cotizacion'].get('cliente') or ''}"
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{E(titulo)}</title>'
            f'<style>{css}</style></head><body>{cuerpo}</body></html>'), total
