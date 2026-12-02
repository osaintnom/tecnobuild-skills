#!/usr/bin/env python3
"""Junta los Excel de todos los proveedores en un Excel maestro.

Uso:
    python3 scripts/consolidar_maestro.py              arma Catalogos/TB-modelos-MAESTRO.xlsx
    python3 scripts/consolidar_maestro.py --siguientes muestra el próximo código libre por categoría

Lee  Catalogos/PROCESAMIENTO/<PROVEEDOR-EDICION>/TB-catalogo-*.xlsx  (los Excel de cada proveedor).
El maestro NO se edita a mano: se regenera. Los cambios se hacen en el Excel de cada proveedor.

Controles:
- Código TB repetido entre proveedores  -> hoja Conflictos y aviso (hay que renumerar).
- Mismo tipo de producto con las mismas medidas en dos proveedores -> hoja "Posibles repetidos".
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from armar_excel import hoja  # noqa: E402  (mismo formato de hojas)

import rutas  # noqa: E402

RAIZ = rutas.raiz()            # Catalogos (carpeta de trabajo)
PROC = rutas.procesamiento()   # Catalogos/PROCESAMIENTO
SALIDA = os.path.join(RAIZ, "TB-modelos-MAESTRO.xlsx")
NO_PROVEEDOR = {"_sistema", "_figma"}


def carpetas_proveedor():
    out = []
    for d in sorted(os.listdir(PROC)):
        ruta = os.path.join(PROC, d)
        if d in NO_PROVEEDOR or d.startswith(".") or not os.path.isdir(ruta):
            continue
        out.append(ruta)
    return out


def leer(ws):
    cab = [c.value for c in ws[1]]
    return [dict(zip(cab, r)) for r in ws.iter_rows(min_row=2, values_only=True) if any(v not in (None, "") for v in r)]


def codigos_familia_usados():
    """{código familia: proveedor} desde todos los familias-tb.json (incluye los que aún no tienen Excel)."""
    usados = defaultdict(list)
    for c in carpetas_proveedor():
        j = os.path.join(c, "datos", "familias-tb.json")  # noqa
        if os.path.exists(j):
            for f in json.load(open(j, encoding="utf-8"))["familias"]:
                usados[f["tb"]].append(os.path.basename(c))
    return usados


def siguientes():
    usados = codigos_familia_usados()
    por_cat = defaultdict(int)
    for cod in usados:
        m = re.match(r"TB-[A-Z]{2}-([A-Z]{2})(\d+)$", cod)
        if m:
            por_cat[m.group(1)] = max(por_cat[m.group(1)], int(m.group(2)))
    print("Próximo código de familia libre por categoría:")
    for cat in sorted(por_cat):
        print(f"  {cat}: TB-{cat}{por_cat[cat] + 1:02d}   (último usado TB-{cat}{por_cat[cat]:02d})")
    print("  Categoría nueva: agregala en datos/rubros.json del repo tecnobuild-skills (y en familias-tb.json), empieza en 01.")
    rep = {k: v for k, v in usados.items() if len(v) > 1}
    if rep:
        print("ATENCIÓN, códigos usados por más de un proveedor:")
        for k, v in rep.items():
            print(f"  {k}: {', '.join(v)}")


def main():
    if "--siguientes" in sys.argv:
        siguientes()
        return
    familias, modelos, resumen = [], [], []
    for c in carpetas_proveedor():
        prov = os.path.basename(c)
        xs = [x for x in glob.glob(os.path.join(c, "TB-catalogo-*.xlsx")) if not os.path.basename(x).startswith("~$")]
        if not xs:
            print(f"  (sin Excel todavía) {prov}")
            continue
        wb = load_workbook(xs[0], data_only=True)
        fs, ms = leer(wb["Familias"]), leer(wb["Modelos"])
        for f in fs:
            f["Proveedor"] = prov
        for m in ms:
            m["Proveedor"] = prov
            fam = next((f for f in fs if f["Código TB"] == m["Familia"]), {})
            m.setdefault("Categoría", fam.get("Categoría", ""))
            m.setdefault("Rubro", fam.get("Rubro", ""))
        familias += fs
        modelos += ms
        resumen.append({"Proveedor": prov, "Iniciales": (re.match(r"TB-([A-Z]{2})-", fs[0]["Código TB"]) or [None, ""])[1], "Familias": len(fs), "Modelos": len(ms),
                        "Activos": sum(1 for m in ms if str(m.get("Activo", "Sí")).lower() != "no"),
                        "Excel": os.path.relpath(xs[0], RAIZ)})

    # Conflictos: mismo código TB en dos proveedores
    por_cod = defaultdict(set)
    for m in modelos:
        por_cod[m["Código TB"]].add(m["Proveedor"])
    for f in familias:
        por_cod[f["Código TB"]].add(f["Proveedor"])
    conflictos = [{"Código TB": k, "Proveedores": ", ".join(sorted(v))} for k, v in por_cod.items() if len(v) > 1]

    # Posibles repetidos: misma categoría + mismas medidas, distinto proveedor
    grupos = defaultdict(list)
    for m in modelos:
        if m.get("Ancho (mm)") and m.get("Prof. (mm)") and m.get("Alto (mm)"):
            grupos[(m["Categoría"], m["Ancho (mm)"], m["Prof. (mm)"], m["Alto (mm)"])].append(m)
    repetidos = []
    for (cat, a, p, h), ms in grupos.items():
        provs = sorted({m["Proveedor"] for m in ms})
        if len(provs) > 1:
            repetidos.append({"Categoría": cat, "Medidas (mm)": f"{a} × {p} × {h}", "Proveedores": ", ".join(provs),
                              "Códigos TB": ", ".join(sorted({m["Código base"] for m in ms}))})

    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet("LEEME")
    for t in ["TECNO.BUILD · Maestro de modelos (todos los proveedores)", "",
              "No se edita a mano: se regenera con consolidar_maestro.py (skill catalogos-tecnobuild)",
              "Los cambios se hacen en el Excel de cada proveedor (carpeta PROVEEDOR-EDICION).", "",
              "Columnas grises = uso interno (proveedor, código del proveedor, costo, precio).",
              "CÓDIGO TB:  TB-<proveedor>-<familia>-<modelo>[-variantes]   Ej.: TB-TK-PA02-050 (Taka, familia PA02, modelo 050).",
              "Proveedor = 2 letras (hoja Resumen). Familia = 2 letras de categoría + 2 dígitos (hoja Códigos). El rubro NO va en el código.",
              "Un código entregado no se cambia ni se reutiliza. Los modelos nuevos toman el número siguiente.", "",
              "Conflictos: códigos TB repetidos entre proveedores. Tiene que estar vacía.",
              "Posibles repetidos: mismo tipo de producto con las mismas medidas en dos proveedores. Elegir cuál publicar."]:
        ws.append([t])
    ws["A1"].font = Font(name="Arial", bold=True, size=14)
    ws.column_dimensions["A"].width = 110

    por_rubro = defaultdict(lambda: {"Familias": 0, "Modelos": 0, "Proveedores": set(), "Categorías": set()})
    for f in familias:
        r = por_rubro[f.get("Rubro") or "Sin rubro"]
        r["Familias"] += 1
        r["Proveedores"].add(f["Proveedor"])
        r["Categorías"].add(f.get("Categoría") or "")
    for m in modelos:
        por_rubro[m.get("Rubro") or "Sin rubro"]["Modelos"] += 1
    rub_rows = [{"Rubro": k, "Categorías": ", ".join(sorted(v["Categorías"])), "Familias": v["Familias"], "Modelos": v["Modelos"],
                 "Proveedores": ", ".join(sorted(v["Proveedores"]))} for k, v in sorted(por_rubro.items())]
    hoja(wb, "Rubros", ["Rubro", "Categorías", "Familias", "Modelos", "Proveedores"], rub_rows, internas=("Proveedores",),
         anchos={"Rubro": 32, "Categorías": 70, "Proveedores": 40})
    hoja(wb, "Resumen", ["Proveedor", "Iniciales", "Familias", "Modelos", "Activos", "Excel"], resumen, internas=("Proveedor", "Excel"),
         anchos={"Excel": 60, "Proveedor": 24})
    fcols = ["Código TB", "Rubro", "Categoría", "Línea", "Nombre", "Subtítulo", "Descripción", "Activa", "Modelos", "Proveedor", "Nombre proveedor"]
    hoja(wb, "Familias", fcols, familias, internas=("Proveedor", "Nombre proveedor"),
         anchos={"Nombre": 44, "Subtítulo": 36, "Descripción": 70, "Nombre proveedor": 44, "Categoría": 28, "Proveedor": 20, "Rubro": 30})
    mcols = ["Código TB", "Código base", "Familia", "Rubro", "Categoría", "Nombre", "Mueble (mm)", "Medida / modelo", "Niveles", "Variante", "Color",
             "Ancho (mm)", "Prof. (mm)", "Alto (mm)", "Medida (texto)", "Detalle", "Materiales", "Activo",
             "Proveedor", "Código proveedor", "Costo USD", "Precio venta USD"]
    hoja(wb, "Modelos", mcols, modelos, internas=("Proveedor", "Código proveedor", "Costo USD", "Precio venta USD"),
         anchos={"Código TB": 24, "Nombre": 40, "Detalle": 50, "Materiales": 40, "Medida (texto)": 36, "Código proveedor": 24, "Categoría": 26, "Proveedor": 20, "Rubro": 30})
    pref = defaultdict(lambda: {"fams": [], "provs": set(), "cat": "", "rub": ""})
    for f in familias:
        m = re.match(r"TB-[A-Z]{2}-([A-Z]{2})\d+$", f["Código TB"])
        if m:
            d = pref[m.group(1)]
            d["fams"].append(f["Código TB"].split("-", 2)[2])
            d["provs"].add(f["Proveedor"])
            d["cat"], d["rub"] = f.get("Categoría", ""), f.get("Rubro", "")
    cod_rows = [{"Prefijo": k, "Categoría": v["cat"], "Rubro": v["rub"], "Familias": len(v["fams"]),
                 "Del / al": (min(v["fams"]) if len(v["fams"]) == 1 else f"{min(v['fams'])} a {max(v['fams'])}"), "Proveedores": ", ".join(sorted(v["provs"]))}
                for k, v in sorted(pref.items())]
    hoja(wb, "Códigos", ["Prefijo", "Categoría", "Rubro", "Familias", "Del / al", "Proveedores"], cod_rows,
         internas=("Proveedores",), anchos={"Categoría": 40, "Rubro": 32, "Proveedores": 30, "Del / al": 16})
    hoja(wb, "Conflictos", ["Código TB", "Proveedores"], conflictos, anchos={"Proveedores": 60})
    hoja(wb, "Posibles repetidos", ["Categoría", "Medidas (mm)", "Proveedores", "Códigos TB"], repetidos,
         internas=("Proveedores",), anchos={"Categoría": 28, "Medidas (mm)": 22, "Proveedores": 40, "Códigos TB": 60})
    wb.save(SALIDA)
    print(f"OK {SALIDA}")
    print(f"   proveedores: {len(resumen)} · familias: {len(familias)} · modelos: {len(modelos)}")
    print(f"   conflictos de código: {len(conflictos)} · posibles repetidos: {len(repetidos)}")
    if conflictos:
        print("   ATENCIÓN: hay códigos TB repetidos entre proveedores. Renumerá en familias-tb.json y regenerá.")


if __name__ == "__main__":
    main()
