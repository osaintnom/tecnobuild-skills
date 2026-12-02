#!/usr/bin/env python3
"""Arma el Excel maestro del catálogo a partir de la transcripción del proveedor.

Uso:
    python3 armar_excel.py CARPETA_PROVEEDOR
    (ej. python3 scripts/armar_excel.py HNOSS-2026.8)

Lee:
    CARPETA/datos/transcripcion.json   lo que dice el catálogo del proveedor (tal cual)
    CARPETA/datos/familias-tb.json     nombres, códigos y textos TECNO.BUILD
Escribe:
    CARPETA/TB-catalogo-<CARPETA>.xlsx  hojas LEEME, Familias, Modelos, Imagenes, Dudas

Si el Excel ya existe, NO pisa lo que el equipo cargó a mano en las columnas
editables (estado de imagen, activo, costo, precio, notas): las conserva por clave.
"""
import json
import os
import re
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

CARBON, HUESO, NARANJA, GRIS_INT, LINEA = "1C1C1C", "FAFAF5", "D16B21", "E4E3DC", "DCDAD1"
F_HEAD = PatternFill("solid", fgColor=CARBON)
F_INT = PatternFill("solid", fgColor=GRIS_INT)
F_INT_HEAD = PatternFill("solid", fgColor="66655F")
F_EDIT = PatternFill("solid", fgColor="FFF4EA")
FONT_HEAD = Font(name="Arial", bold=True, color=HUESO, size=10)
FONT = Font(name="Arial", size=10)
BORDE = Border(bottom=Side(style="thin", color=LINEA))

# Estado inicial de cada foto principal (revisión visual del 24.11.2026).
# Editar = hay que retocarla antes de publicarla. Revisar = marcas de terceros visibles.
REVISION_FOTOS = {
    "p11a": ("Editar", "Leyenda en chino sobreimpresa arriba a la izquierda"),
    "p21a": ("Editar", "Leyenda en chino sobreimpresa arriba a la izquierda"),
    "p25b": ("Editar", "Leyenda en chino sobreimpresa arriba"),
    "p02b": ("Usar", "Marcas de terceros en objetos de muestra: se aceptan"),
    "p22b": ("Usar", "Marcas de terceros en objetos de muestra: se aceptan"),
    "p23b": ("Usar", "Marcas de terceros en objetos de muestra: se aceptan"),
    "p24a": ("Usar", "Marcas de terceros en objetos de muestra: se aceptan"),
    "p24b": ("Usar", "Marcas de terceros en objetos de muestra: se aceptan"),
    "p16b": ("Duplicada", "Misma foto que p16a"),
    "p17b": ("Revisar", "Foto parecida a p17a: elegir una"),
    "p18b": ("Duplicada", "Misma foto que p18a"),
    "p19b": ("Duplicada", "Misma foto que p19a"),
}


def cargar_familias(carpeta):
    """familias-tb.json del proveedor + rubros, categorías y colores globales (datos/rubros.json)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import rutas  # noqa: PLC0415
    glob_ = json.load(open(os.path.join(rutas.DATOS, "rubros.json"), encoding="utf-8"))
    fams = json.load(open(os.path.join(carpeta, "datos", "familias-tb.json"), encoding="utf-8"))
    fams["rubros"] = dict(glob_["rubros"], **fams.get("rubros", {}))
    fams["categorias"] = dict(glob_["categorias"], **fams.get("categorias", {}))
    fams["colores"] = dict(glob_["colores"], **fams.get("colores", {}))
    for k, c in fams["categorias"].items():
        if c.get("rubro") not in fams["rubros"]:
            raise SystemExit(f"ERROR: la categoría {k} no tiene un rubro válido en datos/rubros.json (repo tecnobuild-skills)")
    return fams


def cm(valor):
    """Medida del mueble en mm -> texto en cm para el código (300 -> '30')."""
    return str(int(valor) // 10)


def slug(txt):
    t = txt.upper()
    tabla = {"CHICO": "CH", "MEDIANO": "MD", "GRANDE": "GD", "SUPERIOR, DOBLE FILA": "SUP", "LATERAL IZQ./DER.": "LAT", "SEGÚN MEDIDA": "SM"}
    if t in tabla:
        return tabla[t]
    m = re.match(r"(\d+) NIVELES", t)
    if m:
        return m.group(1) + "N"
    return re.sub(r"[^A-Z0-9]", "", t)[:4] or "X"


def expandir_niveles(cod, medida):
    """'S02G-LD30B30-4/5/6L' + '217x300x1330/1630/1930' -> [(4,'217x300x1330'),...]."""
    m = re.search(r"-(\d(?:/\d)+)L$", cod)
    if not m:
        n = re.search(r"-(\d)L$", cod)
        return [(int(n.group(1)) if n else None, cod, medida)]
    niveles = [int(x) for x in m.group(1).split("/")]
    partes = medida.split("x")
    altos = partes[-1].split("/") if len(partes) == 3 else [""] * len(niveles)
    base = cod[: m.start()]
    out = []
    for i, nv in enumerate(niveles):
        med = "x".join(partes[:2] + [altos[i]]) if len(partes) == 3 and i < len(altos) else medida
        out.append((nv, f"{base}-{nv}L", med))
    return out


def a_w(cod):
    """Código gris -> blanco (S02G-... -> S02W-...)."""
    return re.sub(r"^(S\d+)G", r"\1W", cod)


def colores_de(serie, fam_t):
    c = serie["color"]
    if c in ("5 colores", "4 colores"):
        return fam_t.get("colores", [])
    if " / " in c and "Instalación" not in c:
        return [x.strip() for x in c.split("/")]
    return [c]


def armar_modelos(trans, fams_tb):
    por_bloque = {}
    for f in fams_tb["familias"]:
        for b in f["bloques"]:
            por_bloque[b] = f
    colores = fams_tb["colores"]
    modelos, dudas = [], []
    por_tb = {f["tb"]: f for f in fams_tb["familias"]}
    for ft in trans["familias"]:
        bloque = f"p{ft['pag']:02d}{ft['bloque']}"
        fam = por_tb.get(ft.get("tb")) or por_bloque.get(bloque)
        if not fam:
            dudas.append({"bloque": bloque, "familia": "", "duda": "Bloque sin familia TB en familias-tb.json", "origen": "proceso"})
            continue
        if ft.get("duda"):
            dudas.append({"bloque": bloque, "familia": fam["tb"], "duda": ft["duda"], "origen": "catálogo"})
        series = ft["series"]
        gris = next((s for s in series if isinstance(s.get("filas"), list)), None)
        for s in series:
            filas = s["filas"]
            inferido = False
            if filas in ("igual_G", "igual_G_con_W"):
                filas = [[a_w(r[0])] + r[1:] for r in gris["filas"]]
                inferido = s["filas"] == "igual_G"
                if inferido:
                    dudas.append({"bloque": bloque, "familia": fam["tb"], "duda": "La tabla blanca repite el código gris (S..G). Se usó S..W: confirmar.", "origen": "proceso"})
            mats = s.get("mat", ft.get("mat", []))
            variante = s.get("variante", ft.get("variante", ""))
            for fila in filas:
                if isinstance(fila, dict):  # formato genérico: un modelo por fila con id propio
                    cod, mueble, medida, detalle = fila["cod"], fila.get("texto", ""), fila.get("medida", ""), fila.get("detalle", "")
                    pares = [(None, cod, medida)]
                else:
                    cod, mueble, medida = fila[0], fila[1], fila[2]
                    detalle = fila[3] if len(fila) > 3 else ""
                    pares = expandir_niveles(cod, medida)
                for nv, cod_n, med in pares:
                    for color in colores_de(s, ft):
                        partes = [fam["tb"]]
                        if isinstance(fila, dict):
                            partes.append(fila["id"])
                        else:
                            partes.append(cm(mueble) if isinstance(mueble, int) else slug(str(mueble)))
                        if nv and len(ft.get("niveles", [])) > 1 and not (isinstance(mueble, str) and "niveles" in mueble):
                            partes.append(f"{nv}N")
                        if variante:
                            partes.append(variante.split(" ")[0][:1].upper() if variante[:1] in "ABC" else variante[:1].upper())
                        cc = colores.get(color, "")
                        if cc:
                            partes.append(cc)
                        dims = [x for x in re.split(r"x", med)] if re.fullmatch(r"[\d/]+x[\d/]+x[\d/]+", med or "") else ["", "", ""]
                        modelos.append({
                            "codigo": "-".join(partes),
                            "base": "-".join(partes[:2]),
                            "familia": fam["tb"],
                            "nombre": fam["nombre"],
                            "mueble": mueble if isinstance(mueble, int) else "",
                            "medida_txt": "" if isinstance(mueble, int) else str(mueble),
                            "niveles": nv or "",
                            "variante": variante,
                            "color": color,
                            "ancho": dims[0], "prof": dims[1], "alto": dims[2],
                            "medida_libre": "" if dims[0] else med,
                            "detalle": detalle,
                            "nombre_m": fila.get("nombre", "") if isinstance(fila, dict) else "",
                            "foto_m": fila.get("foto", "") if isinstance(fila, dict) else "",
                            "activo": fila.get("activo", "Sí") if isinstance(fila, dict) else "Sí",
                            "materiales": " · ".join(mats),
                            "prof_mueble": " / ".join(str(p) for p in ft.get("prof", [])),
                            "cod_prov": cod_n if color not in ("Blanco nube",) or s["filas"] not in ("igual_G",) else cod_n,
                            "cod_inferido": "Sí" if inferido else "",
                            "bloque": bloque,
                        })
    vistos = {}
    for m in modelos:
        vistos[m["codigo"]] = vistos.get(m["codigo"], 0) + 1
    for k, v in vistos.items():
        if v > 1:
            dudas.append({"bloque": "", "familia": "-".join(k.split("-")[:3]), "duda": f"Código TB repetido {v} veces: {k}", "origen": "proceso"})
    return modelos, dudas


def leer_editable(ruta, hoja, clave, cols):
    """Devuelve {clave: {col: valor}} de lo que el equipo ya cargó."""
    if not os.path.exists(ruta):
        return {}
    wb = load_workbook(ruta)
    if hoja not in wb.sheetnames:
        return {}
    ws = wb[hoja]
    cab = [c.value for c in ws[1]]
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(cab, row))
        if d.get(clave):
            out[d[clave]] = {c: d.get(c) for c in cols if d.get(c) not in (None, "")}
    return out


def hoja(wb, nombre, columnas, filas, internas=(), editables=(), anchos=None):
    ws = wb.create_sheet(nombre)
    ws.append([c for c in columnas])
    for i, c in enumerate(columnas, 1):
        cel = ws.cell(row=1, column=i)
        cel.font = FONT_HEAD
        cel.fill = F_INT_HEAD if c in internas else F_HEAD
        cel.alignment = Alignment(vertical="center", wrap_text=True)
    for f in filas:
        ws.append([f.get(c, "") for c in columnas])
    for r in ws.iter_rows(min_row=2):
        for cel in r:
            col = columnas[cel.column - 1]
            cel.font = FONT
            cel.border = BORDE
            if col in internas:
                cel.fill = F_INT
            elif col in editables:
                cel.fill = F_EDIT
    ws.freeze_panes = "B2"
    ws.row_dimensions[1].height = 32
    for i, c in enumerate(columnas, 1):
        ancho = (anchos or {}).get(c, max(10, min(40, len(c) + 4)))
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = ancho
    ws.auto_filter.ref = ws.dimensions
    return ws


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    carpeta = sys.argv[1].rstrip("/")
    nombre = os.path.basename(carpeta)
    datos = os.path.join(carpeta, "datos")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from prefijar_proveedor import prefijar
    prefijar(carpeta)  # TB-PA02-050 -> TB-TK-PA02-050
    trans = json.load(open(os.path.join(datos, "transcripcion.json"), encoding="utf-8"))
    fams = cargar_familias(carpeta)
    salida = os.path.join(carpeta, f"TB-catalogo-{nombre}.xlsx")

    prev_mod = leer_editable(salida, "Modelos", "Código TB", ["Activo", "Costo USD", "Precio venta USD", "Notas internas"])
    prev_img = leer_editable(salida, "Imagenes", "Bloque", ["Estado", "Motivo", "Archivo editado", "Usar en catálogo"])
    prev_fam = leer_editable(salida, "Familias", "Código TB", ["Nombre", "Subtítulo", "Descripción", "Foto (bloque)", "Activa"])
    prev_dud = leer_editable(salida, "Dudas", "Duda", ["Respuesta del proveedor", "Estado"])

    modelos, dudas = armar_modelos(trans, fams)
    dudas += [{"bloque": d["bloque"], "familia": "", "duda": d["duda"], "origen": "catálogo"} for d in fams.get("dudas_extra", [])]
    wb = Workbook()
    wb.remove(wb.active)

    # LEEME
    ws = wb.create_sheet("LEEME")
    texto = [
        f"TECNO.BUILD · Catálogo {nombre}",
        "",
        "Hojas",
        "Familias: lo que ve el cliente (nombre, subtítulo, descripción, foto). Editá acá los textos.",
        "Modelos: un código TB por modelo y color. 'Activo' = No lo saca del catálogo.",
        "Imagenes: estado de cada foto. Editar = hay que retocarla y dejarla en imagenes/03-editadas con el mismo nombre.",
        "Dudas: preguntas para el proveedor. Cargá la respuesta y cambiá el estado.",
        "",
        "Colores de columna",
        "Negro: datos para el catálogo.  Gris: USO INTERNO, nunca sale al cliente (proveedor, costo, precio).",
        "Naranja claro: columnas que completa el equipo.",
        "",
        "Código TB: PROVEEDOR-FAMILIA-MUEBLE(cm)-NIVELES-VARIANTE-COLOR. Ej.: TB-HN-DE01-30-5N-GR = despensero, mueble 30 cm, 5 niveles, gris nube.",
        "Colores: " + " · ".join(f"{v} = {k}" for k, v in fams["colores"].items()),
        "",
        "Al volver a correr armar_excel.py se conservan las columnas editables (naranja claro).",
    ]
    for t in texto:
        ws.append([t])
    ws["A1"].font = Font(name="Arial", bold=True, size=14)
    ws.column_dimensions["A"].width = 120

    # Familias
    cats = fams["categorias"]
    fam_rows = []
    for f in fams["familias"]:
        cat = f["tb"].split("-")[2][:2]
        n = sum(1 for m in modelos if m["familia"] == f["tb"])
        p = prev_fam.get(f["tb"], {})
        fam_rows.append({
            "Código TB": f["tb"], "Rubro": fams["rubros"][cats[cat]["rubro"]]["nombre"], "Categoría": cats[cat]["nombre"], "Línea": cats[cat]["linea"],
            "Nombre": p.get("Nombre", f["nombre"]), "Subtítulo": p.get("Subtítulo", f["sub"]),
            "Descripción": p.get("Descripción", f["desc"]), "Foto (bloque)": p.get("Foto (bloque)", f.get("foto") or f["bloques"][0]),
            "Activa": p.get("Activa", "Sí"), "Modelos": n,
            "Bloques proveedor": ", ".join(f["bloques"]),
            "Nombre proveedor": " / ".join(t["en"] for t in trans["familias"] if f"p{t['pag']:02d}{t['bloque']}" in f["bloques"]),
        })
    hoja(wb, "Familias", ["Código TB", "Rubro", "Categoría", "Línea", "Nombre", "Subtítulo", "Descripción", "Foto (bloque)", "Activa", "Modelos", "Bloques proveedor", "Nombre proveedor"], fam_rows,
         internas=("Bloques proveedor", "Nombre proveedor"), editables=("Nombre", "Subtítulo", "Descripción", "Foto (bloque)", "Activa"),
         anchos={"Nombre": 44, "Subtítulo": 36, "Descripción": 70, "Nombre proveedor": 44, "Categoría": 28, "Rubro": 30})

    # Modelos
    cols = ["Código TB", "Código base", "Familia", "Rubro", "Categoría", "Nombre", "Nombre modelo", "Mueble (mm)", "Medida / modelo", "Niveles", "Variante", "Color",
            "Ancho (mm)", "Prof. (mm)", "Alto (mm)", "Medida (texto)", "Detalle", "Materiales", "Prof. de mueble (mm)", "Activo",
            "Foto modelo", "Código proveedor", "Código inferido", "Bloque", "Costo USD", "Precio venta USD", "Notas internas"]
    filas = []
    for m in modelos:
        p = prev_mod.get(m["codigo"], {})
        filas.append({
            "Código TB": m["codigo"], "Código base": m["base"], "Familia": m["familia"],
            "Rubro": fams["rubros"][cats[m["familia"].split("-")[2][:2]]["rubro"]]["nombre"], "Categoría": cats[m["familia"].split("-")[2][:2]]["nombre"], "Nombre": m["nombre"],
            "Mueble (mm)": m["mueble"], "Medida / modelo": m["medida_txt"], "Niveles": m["niveles"], "Variante": m["variante"],
            "Color": m["color"], "Ancho (mm)": num(m["ancho"]), "Prof. (mm)": num(m["prof"]), "Alto (mm)": num(m["alto"]),
            "Medida (texto)": m["medida_libre"], "Detalle": m["detalle"], "Materiales": m["materiales"],
            "Nombre modelo": m["nombre_m"], "Foto modelo": m["foto_m"],
            "Prof. de mueble (mm)": m["prof_mueble"], "Activo": p.get("Activo", m.get("activo", "Sí")),
            "Código proveedor": m["cod_prov"], "Código inferido": m["cod_inferido"], "Bloque": m["bloque"],
            "Costo USD": p.get("Costo USD", ""), "Precio venta USD": p.get("Precio venta USD", ""), "Notas internas": p.get("Notas internas", ""),
        })
    ws = hoja(wb, "Modelos", cols, filas,
              internas=("Foto modelo", "Código proveedor", "Código inferido", "Bloque", "Costo USD", "Precio venta USD", "Notas internas"),
              editables=("Activo",),
              anchos={"Rubro": 30, "Categoría": 28, "Código TB": 24, "Nombre": 40, "Detalle": 50, "Materiales": 40, "Medida (texto)": 36, "Código proveedor": 24, "Medida / modelo": 18})
    dv = DataValidation(type="list", formula1='"Sí,No"', allow_blank=False)
    ws.add_data_validation(dv)
    col_act = ws.cell(row=1, column=cols.index("Activo") + 1).column_letter
    dv.add(f"{col_act}2:{col_act}{ws.max_row}")

    # Imagenes
    img_rows = []
    if any(f.get("foto") for f in fams["familias"]):
        bloques = [f["foto"] for f in fams["familias"] if f.get("foto")]
        fam_de = {f["foto"]: f["tb"] for f in fams["familias"] if f.get("foto")}
        ruta_foto = "imagenes/02-fotos-principales/{}.jpg"
        REVISION_FOTOS.clear()
        REVISION_FOTOS.update({k: ("Editar", v) for k, v in fams.get("fotos_editar", {}).items()})
    else:
        bloques = [f"p{t['pag']:02d}{t['bloque']}" for t in trans["familias"]]
        fam_de = {b: f["tb"] for f in fams["familias"] for b in f["bloques"]}
        ruta_foto = "imagenes/02-fotos-principales/{}-principal.jpg"
    for b in bloques:
        est, mot = REVISION_FOTOS.get(b, ("Usar", ""))
        p = prev_img.get(b, {})
        img_rows.append({
            "Bloque": b, "Familia TB": fam_de.get(b, ""),
            "Foto principal": ruta_foto.format(b),
            "Estado": p.get("Estado", est), "Motivo": p.get("Motivo", mot),
            "Archivo editado": p.get("Archivo editado", ""),
            "Usar en catálogo": p.get("Usar en catálogo", "No" if est == "Duplicada" else "Sí"),
            "Bloque original (interno)": f"imagenes/01-bloques-originales/{b}-bloque.jpg",
        })
    ws = hoja(wb, "Imagenes", ["Bloque", "Familia TB", "Foto principal", "Estado", "Motivo", "Archivo editado", "Usar en catálogo", "Bloque original (interno)"], img_rows,
              internas=("Bloque original (interno)",), editables=("Estado", "Motivo", "Archivo editado", "Usar en catálogo"),
              anchos={"Foto principal": 48, "Motivo": 50, "Archivo editado": 40, "Bloque original (interno)": 48})
    dv2 = DataValidation(type="list", formula1='"Usar,Editar,Revisar,Duplicada,Descartar,Editada"', allow_blank=False)
    ws.add_data_validation(dv2)
    dv2.add(f"D2:D{ws.max_row}")

    # Dudas
    dud_rows = []
    for d in dudas:
        p = prev_dud.get(d["duda"], {})
        dud_rows.append({"Familia": d["familia"], "Bloque": d["bloque"], "Origen": d["origen"], "Duda": d["duda"],
                         "Respuesta del proveedor": p.get("Respuesta del proveedor", ""), "Estado": p.get("Estado", "Abierta")})
    hoja(wb, "Dudas", ["Familia", "Bloque", "Origen", "Duda", "Respuesta del proveedor", "Estado"], dud_rows,
         editables=("Respuesta del proveedor", "Estado"), anchos={"Duda": 90, "Respuesta del proveedor": 50})

    wb.save(salida)
    print(f"OK {salida}")
    print(f"   familias: {len(fam_rows)} · modelos: {len(filas)} · fotos: {len(img_rows)} · dudas: {len(dud_rows)}")
    edit = [r["Bloque"] for r in img_rows if r["Estado"] in ("Editar", "Revisar")]
    print(f"   fotos para editar/revisar: {', '.join(edit)}")


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return v or ""


if __name__ == "__main__":
    main()
