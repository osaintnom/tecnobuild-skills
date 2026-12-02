"""Arma el Excel modelo TECNO.BUILD (v2.1) a partir de lo que interpretaste de la cotización del proveedor.

Uso: python3 armar_excel.py datos.json [--salida CARPETA]

Entrada: JSON con el formato de references/proveedor-esquema.md.
Salida: TECNOBUILD-desde-proveedor-{referencia}.xlsx y dudas-proveedor-{referencia}.md

El script convierte las medidas a centímetros, pasa el código y el costo del proveedor a las
columnas internas y deja el precio de venta vacío. Nunca completa precios de venta.
"""
import argparse
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import plantilla_excel  # noqa: E402

FACTOR_CM = {"mm": Decimal("0.1"), "cm": Decimal("1"), "m": Decimal("100"), "in": Decimal("2.54")}


def a_cm(valor, unidad):
    if valor in (None, ""):
        return None
    try:
        v = Decimal(str(valor).replace(",", ".")) * FACTOR_CM[unidad]
    except (InvalidOperation, KeyError):
        raise ValueError(f"Medida inválida: {valor!r} {unidad!r}")
    v = v.quantize(Decimal("0.1"))
    return str(int(v)) if v == v.to_integral() else str(v).replace(".", ",")


def medidas_texto(m):
    """{"ancho": 2.0, "alto": 2.1, "prof": null, "unidad": "m", "detalle": "2 hojas corredizas"} -> '200 × 210 alto · 2 hojas corredizas'"""
    if not m:
        return None, None
    unidad = (m.get("unidad") or "").lower().strip()
    if unidad not in FACTOR_CM:
        return None, f"unidad de medida desconocida ({m.get('unidad')!r})"
    an, al, pr = (a_cm(m.get(k), unidad) for k in ("ancho", "alto", "prof"))
    partes = []
    if an and al:
        partes.append(f"{an} × {al} alto" + (f" × {pr} prof." if pr else ""))
    elif an or al:
        partes.append(" × ".join(x for x in [an, al] if x))
    if m.get("detalle"):
        partes.append(str(m["detalle"]))
    nota = None if unidad == "cm" else f"medidas convertidas de {unidad} a cm"
    return (" · ".join(partes) or None), nota


def nombre_archivo(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s or "proveedor").strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("--salida")
    a = ap.parse_args()
    out = a.salida or ("/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.getcwd())
    os.makedirs(out, exist_ok=True)
    d = json.load(open(a.json, encoding="utf-8"))
    prov = d.get("proveedor", {})
    dudas = list(d.get("dudas", []))
    items = []
    for i, it in enumerate(d.get("items", []), start=1):
        etiqueta = it.get("codigo_fabrica") or f"ítem {i}"
        med, nota = medidas_texto(it.get("medidas"))
        if med is None:
            dudas.append(f"{etiqueta}: sin medidas{' (' + nota + ')' if nota else ''}.")
        if it.get("cantidad") in (None, ""):
            dudas.append(f"{etiqueta}: sin cantidad.")
        if it.get("costo_unitario") in (None, ""):
            dudas.append(f"{etiqueta}: el proveedor no indica precio unitario.")
        items.append({
            "op": it.get("opcion", 1), "codigo": it.get("codigo"), "nombre": it.get("nombre"), "ubicacion": it.get("ubicacion"),
            "medidas": med, "cant": it.get("cantidad"), "esp": "\n".join(it.get("especificaciones") or []) or None,
            "plano": it.get("plano"), "precio": None, "cod_fab": it.get("codigo_fabrica"),
            "costo": it.get("costo_unitario"), "img_prov": os.path.basename(it["imagen"]) if it.get("imagen") else None,
        })
    if any(m.get("medidas", {}) and (m["medidas"].get("unidad") or "").lower() not in ("cm", "") for m in d.get("items", [])):
        dudas.append("Medidas convertidas a centímetros desde la unidad del proveedor. Revisá contra los planos del cliente.")
    opciones = d.get("opciones") or [{"nombre": None, "material": None}]
    datos = {"cot": d.get("cot", {}), "opciones": opciones, "incluye": [], "items": items}
    ref = nombre_archivo(prov.get("referencia") or prov.get("fecha") or "proveedor")
    ruta_xlsx = os.path.join(out, f"TECNOBUILD-desde-proveedor-{ref}.xlsx")
    plantilla_excel.construir(datos).save(ruta_xlsx)

    total_prov = None
    try:
        total_prov = sum(Decimal(str(it["costo_unitario"])) * int(it["cantidad"]) for it in d.get("items", [])
                         if it.get("costo_unitario") not in (None, "") and it.get("cantidad") not in (None, ""))
    except (InvalidOperation, ValueError):
        pass
    if total_prov is not None:
        fmt = lambda x: f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")  # noqa: E731
        resumen_total = (f"- Suma de costos (unitario × cantidad): {prov.get('moneda', 'USD')} {fmt(total_prov)}")
        if prov.get("total_numero") not in (None, ""):
            indicado = Decimal(str(prov["total_numero"]))
            if indicado != total_prov:
                dudas.append(f"El total del proveedor ({fmt(indicado)}) no coincide con la suma de unitario × cantidad ({fmt(total_prov)}); "
                             f"diferencia {fmt(total_prov - indicado)}. Suele ser redondeo del proveedor: revisá la fila que no cierra.")
                # filas que no cierran
                for it in d.get("items", []):
                    if it.get("total_proveedor") not in (None, "") and it.get("costo_unitario") not in (None, "") and it.get("cantidad"):
                        calc = Decimal(str(it["costo_unitario"])) * int(it["cantidad"])
                        if calc != Decimal(str(it["total_proveedor"])):
                            dudas.append(f"{it.get('codigo_fabrica')}: {it['costo_unitario']} × {it['cantidad']} = {fmt(calc)}, el proveedor puso {fmt(Decimal(str(it['total_proveedor'])))}.")
    else:
        resumen_total = None
    lineas = [f"# Desde proveedor · {prov.get('referencia') or ''}", "",
              "## Datos internos del proveedor (no van al cliente)",
              *[f"- {k.replace('_', ' ').capitalize()}: {v}" for k, v in prov.items() if v not in (None, "") and k != "total_numero"]]
    if resumen_total:
        lineas.append(resumen_total)
    lineas += ["", f"## Ítems pasados al Excel: {len(items)}", "",
               "## Dudas y cosas para revisar", *([f"- {x}" for x in dudas] or ["- Ninguna."]), "",
               "## Antes de pedir la cotización",
               "- Cargá el **precio de venta unitario** de cada ítem (columna I). Está vacío a propósito.",
               "- Completá Datos (N°, cliente, obra, tipo de cambio) y revisá nombres, medidas y especificaciones.",
               "- Si tenés planos del cliente, completá la columna Plano.",
               "", f"Excel: {ruta_xlsx}"]
    ruta_md = os.path.join(out, f"dudas-proveedor-{ref}.md")
    open(ruta_md, "w", encoding="utf-8").write("\n".join(lineas))
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
