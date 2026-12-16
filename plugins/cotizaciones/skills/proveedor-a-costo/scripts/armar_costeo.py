"""Arma el costeo de importación TECNO.BUILD (costo puesto en obra) desde costeo.json.

Uso: python3 armar_costeo.py costeo.json [--salida CARPETA]

Entrada: JSON con el formato de references/esquema.md.
Salida:
  Costeo-{referencia}.html   página que se recalcula sola al cambiar cualquier valor.
  Costeo-{referencia}-faltantes.md   lo que falta o está sin confirmar.
Además imprime el resumen (el mismo que calcula la página) para mostrarlo en el chat.

Un solo juego de valores por producto: FOB y cantidad de la factura comercial.
Sobre ese valor se calcula el valor en aduana (CIF), los tributos y el costo.
"""
import argparse
import hashlib
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))

GASTOS_ORIGEN = [("armado_carga", "Armado de carga"), ("guia", "Guía / BL"), ("thc", "THC origen")]
GASTOS_DESTINO = [("tca", "TCA / terminal"), ("documentos", "Documentos"),
                  ("gastos_locales", "Gastos locales"), ("honorarios_despachante", "Honorarios despachante"),
                  ("flete_interno", "Flete interno a obra")]

def num(v):
    """Acepta 1234.5, "1234.5", "1.234,5" o "0,5"."""
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).strip().replace(" ", "")
    if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", t):  # 1.200 = mil doscientos
        t = t.replace(".", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def pct(v):
    n = num(v)
    return None if n is None else n / 100


# ---------- cálculo en Python (espejo exacto de calcular() en assets/costeo.html) ----------

def calcular(d):
    fl = d.get("flete", {})
    flete = num(fl.get("total"))
    if flete is None:
        flete = (num(fl.get("cantidad")) or 0) * (num(fl.get("tarifa")) or 0)
    seguro_pct = pct(d.get("seguro_pct")) or 0
    origen = sum(num(d.get("gastos_origen", {}).get(k)) or 0 for k, _ in GASTOS_ORIGEN)
    destino = sum(num(d.get("gastos_destino", {}).get(k)) or 0 for k, _ in GASTOS_DESTINO)
    per = d.get("percepciones", {})
    gan_pct, iibb_pct = pct(per.get("ganancias_pct")) or 0, pct(per.get("iibb_pct")) or 0
    sumar_gan, sumar_iibb = bool(per.get("sumar_ganancias_al_costo")), bool(per.get("sumar_iibb_al_costo"))
    tc = d.get("tipo_cambio", {})
    tc_of = num(tc.get("oficial"))
    tc_pago = num(tc.get("pago")) or tc_of

    prods = [p for p in d.get("productos", []) if num(p.get("cantidad"))]
    fob_total = sum(num(p["cantidad"]) * (num(p.get("fob_unit")) or 0) for p in prods)
    filas = []
    for p in prods:
        q = num(p["cantidad"])
        fob = q * (num(p.get("fob_unit")) or 0)
        share = fob / fob_total if fob_total else 0
        f_fl, f_seg = share * flete, fob * seguro_pct
        cif = fob + f_fl + f_seg
        der = cif * (pct(p.get("derechos_pct")) or 0)
        est = cif * (pct(p.get("estadistica_pct")) or 0)
        base = cif + der + est
        iva = base * (pct(p.get("iva_pct")) or 0)
        ivaa = base * (pct(p.get("iva_adicional_pct")) or 0)
        gan, iibb = base * gan_pct, base * iibb_pct
        gastos = share * (origen + destino)
        landed = fob + f_fl + f_seg + der + est + gastos + (gan if sumar_gan else 0) + (iibb if sumar_iibb else 0)
        m2 = num(p.get("m2_por_unidad"))
        filas.append(dict(producto=p.get("producto"), proveedor=p.get("proveedor"), cantidad=q, fob=fob, cif=cif,
                          derechos=der, estadistica=est, iva=iva, iva_adicional=ivaa, ganancias=gan, iibb=iibb,
                          landed=landed, landed_unit=landed / q, landed_iva_unit=(landed + iva + ivaa) / q,
                          landed_m2=landed / (q * m2) if m2 else None))
    t = {k: sum(f[k] for f in filas) for k in
         ("fob", "cif", "derechos", "estadistica", "iva", "iva_adicional", "ganancias", "iibb", "landed")}
    t.update(flete=flete, seguro=fob_total * seguro_pct, origen=origen, destino=destino, productos=len(filas))
    t["landed_iva"] = t["landed"] + t["iva"] + t["iva_adicional"]
    t["desembolso"] = t["landed_iva"] + (0 if sumar_gan else t["ganancias"]) + (0 if sumar_iibb else t["iibb"])
    tributos_ars = t["derechos"] + t["estadistica"] + (t["ganancias"] if sumar_gan else 0) + (t["iibb"] if sumar_iibb else 0)
    if tc_of:
        t["landed_ars"] = (t["landed"] - tributos_ars) * tc_pago + tributos_ars * tc_of
        t["landed_usd_efectivo"] = t["landed_ars"] / tc_pago
    return t, filas


# ---------- faltantes ----------

def faltantes(d):
    """Lista de (texto, crítico). Crítico = sin ese dato el landed no es real (flete, tributos, FOB)."""
    out = []
    fl = d.get("flete", {})
    if num(fl.get("total")) is None and (num(fl.get("cantidad")) is None or num(fl.get("tarifa")) is None):
        out.append(("Flete internacional: falta el total o la cantidad (m³ / kg) y la tarifa del forwarder.", True))
    if d.get("seguro_pct") in (None, ""):
        out.append(("Seguro: falta el % (lo da el forwarder o la aseguradora).", False))
    for grupo, lista in (("gastos_origen", GASTOS_ORIGEN), ("gastos_destino", GASTOS_DESTINO)):
        sin = [nombre for k, nombre in lista if d.get(grupo, {}).get(k) in (None, "")]
        if sin:
            lugar = "origen" if grupo == "gastos_origen" else "destino"
            out.append((f"Gastos en {lugar} sin dato (cuentan como 0): {', '.join(sin)}.", False))
    per = d.get("percepciones", {})
    sin = [n for k, n in (("ganancias_pct", "Ganancias"), ("iibb_pct", "IIBB")) if per.get(k) in (None, "")]
    if sin:
        out.append((f"Percepciones sin %: {' y '.join(sin)} (las confirma el despachante).", False))
    if not num(d.get("tipo_cambio", {}).get("oficial")):
        out.append(("Tipo de cambio oficial: falta (sin él no hay valores en pesos).", False))
    por_ncm = {}
    for i, p in enumerate(d.get("productos", []), 1):
        n = p.get("producto") or f"producto {i}"
        if not num(p.get("cantidad")):
            out.append((f"{n}: falta la cantidad.", True))
        if num(p.get("fob_unit")) is None:
            out.append((f"{n}: falta el FOB unitario.", True))
        if not p.get("ncm"):
            out.append((f"{n}: falta la posición arancelaria (NCM).", True))
            continue
        g = por_ncm.setdefault(p["ncm"], {"n": 0, "sin_confirmar": 0, "faltan": set()})
        g["n"] += 1
        if (p.get("ncm_estado") or "").lower() != "confirmada":
            g["sin_confirmar"] += 1
        for k, nombre in (("derechos_pct", "derechos"), ("estadistica_pct", "estadística"),
                          ("iva_pct", "IVA"), ("iva_adicional_pct", "IVA adicional")):
            if p.get(k) in (None, ""):
                g["faltan"].add(nombre)
    orden = ["derechos", "estadística", "IVA", "IVA adicional"]
    for ncm, g in por_ncm.items():
        cuantos = f"{g['n']} producto{'s' if g['n'] > 1 else ''}"
        if g["faltan"]:
            lista = [x for x in orden if x in g["faltan"]]
            critico = bool(set(lista) - {"IVA adicional"})
            out.append((f"NCM {ncm} ({cuantos}): falta el % de {', '.join(lista)}.", critico))
        if g["sin_confirmar"]:
            out.append((f"NCM {ncm} ({cuantos}): sin confirmar con el despachante.", False))
    return out


def control(d):
    ps = [p for p in d.get("productos", []) if num(p.get("cantidad"))]
    unidades = sum(num(p["cantidad"]) for p in ps)
    m2 = sum(num(p["cantidad"]) * num(p["m2_por_unidad"]) for p in ps if num(p.get("m2_por_unidad")))
    return len(ps), unidades, m2


# ---------- HTML ----------

def armar_html(d):
    with open(os.path.join(AQUI, "..", "assets", "costeo.html"), encoding="utf-8") as fh:
        plantilla = fh.read()
    datos = dict(d)
    # La página guarda los cambios en el navegador; un costeo regenerado arranca de cero.
    datos["_id"] = hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    return plantilla.replace("/*DATOS*/", js)


def nombre_archivo(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s or "costeo").strip("-")


def usd(v):
    return f"USD {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("--salida", default=".")
    a = ap.parse_args()
    with open(a.json, encoding="utf-8") as fh:
        d = json.load(fh)
    for p in d.get("productos", []):
        for k in ("fob_declarado", "fob_declarado_unit", "cantidad_declarada", "flete_declarado"):
            if k in p or k in d:
                sys.exit(f"El campo {k!r} no se usa: el costeo lleva un solo FOB y una sola cantidad, "
                         "los de la factura comercial.")
    os.makedirs(a.salida, exist_ok=True)
    base = os.path.join(a.salida, f"Costeo-{nombre_archivo(d.get('referencia'))}")
    with open(base + ".html", "w", encoding="utf-8") as fh:
        fh.write(armar_html(d))

    t, filas = calcular(d)
    falta = faltantes(d)
    with open(base + "-faltantes.md", "w", encoding="utf-8") as fh:
        fh.write(f"# Faltantes · {d.get('referencia') or 'costeo'}\n\n")
        fh.write("\n".join(f"- {'**Crítico.** ' if c else ''}{x}" for x, c in falta) if falta else "Nada pendiente.")
        fh.write("\n")

    print(f"Página: {base}.html")
    criticos = sum(1 for _, c in falta if c)
    print(f"Faltantes: {base}-faltantes.md ({len(falta)}, {criticos} críticos)")
    n, unidades, m2 = control(d)
    print(f"\nCONTROL contra el documento de la fábrica: {n} ítems · {unidades:g} unidades · "
          f"{usd(t['fob'])} FOB" + (f" · {m2:,.2f} m²".replace(",", "X").replace(".", ",").replace("X", ".") if m2 else ""))
    print("\nRESUMEN" + (" · INCOMPLETO: el landed no incluye todo lo que falta" if criticos else ""))
    for label, k in (("FOB total", "fob"), ("Flete internacional", "flete"), ("Seguro", "seguro"),
                     ("CIF · valor en aduana", "cif"), ("Derechos", "derechos"), ("Estadística", "estadistica"),
                     ("IVA", "iva"), ("IVA adicional", "iva_adicional"), ("Percep. Ganancias", "ganancias"),
                     ("Percep. IIBB", "iibb"), ("Gastos origen", "origen"), ("Gastos destino", "destino"),
                     ("LANDED NETO TOTAL", "landed"), ("LANDED c/ IVA", "landed_iva"), ("DESEMBOLSO", "desembolso")):
        print(f"  {label:<24}{usd(t[k]):>18}")
    if "landed_ars" in t:
        print(f"  {'Landed neto ARS':<24}{('ARS ' + format(round(t['landed_ars']), ',')).replace(',', '.'):>18}")
        print(f"  {'Landed USD efectivo':<24}{usd(t['landed_usd_efectivo']):>18}")
    print("\nPOR PRODUCTO (unitario)")
    for f in filas:
        m2 = f"  · {usd(f['landed_m2'])}/m²" if f["landed_m2"] else ""
        print(f"  {f['producto']} ({f['cantidad']:g}): neto {usd(f['landed_unit'])} · c/IVA {usd(f['landed_iva_unit'])}{m2}")


if __name__ == "__main__":
    main()
