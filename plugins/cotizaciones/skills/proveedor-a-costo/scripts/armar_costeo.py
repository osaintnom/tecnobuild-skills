"""Arma el costeo de importación TECNO.BUILD (costo puesto en obra) desde costeo.json.

Uso: python3 armar_costeo.py costeo.json [--salida CARPETA]

Entrada: JSON con el formato de references/esquema.md.
Salida:
  Costeo-{referencia}.xlsx   Excel con fórmulas vivas: si cambiás un valor, se recalcula todo.
  Costeo-{referencia}-faltantes.md   lo que falta o está sin confirmar.
Además imprime el resumen (el mismo que calcula el Excel) para mostrarlo en el chat.

Un solo juego de valores por producto: FOB y cantidad de la factura comercial.
Sobre ese valor se calcula el valor en aduana (CIF), los tributos y el costo.
"""
import argparse
import json
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

CARBON, NARANJA, HUESO, GRIS = "1C1C1C", "D16B21", "FAFAF5", "ADADA8"
F_TITULO = Font(name="Arial", bold=True, size=14, color=CARBON)
F_SECCION = Font(name="Arial", bold=True, size=10, color="FFFFFF")
F_LABEL = Font(name="Arial", size=10, color=CARBON)
F_NOTA = Font(name="Arial", size=8, italic=True, color="6B6B66")
F_TOTAL = Font(name="Arial", bold=True, size=11, color=CARBON)
FILL_SECCION = PatternFill("solid", fgColor=CARBON)
FILL_INPUT = PatternFill("solid", fgColor="FFFFFF")
FILL_FORMULA = PatternFill("solid", fgColor="F1F0E8")
FILL_CLAVE = PatternFill("solid", fgColor="FBE3D0")
FILL_FALTA = PatternFill("solid", fgColor="FFF2B3")
BORDE = Border(*(Side(style="thin", color="DCDAD1"),) * 4)
USD = '#,##0.00 "USD"'
ARS = '#,##0 "ARS"'
PCT = "0.00%"
NUM = "#,##0.00"

# Filas fijas de la hoja Costeo (las fórmulas de Productos apuntan acá).
P = {
    "referencia": 3, "fecha": 4,
    "flete_tipo": 7, "flete_cantidad": 8, "flete_tarifa": 9, "flete_informado": 10, "flete": 11,
    "seguro_pct": 12,
    "armado_carga": 15, "guia": 16, "thc": 17, "origen": 18,
    "tca": 21, "documentos": 22, "gastos_locales": 23, "honorarios_despachante": 24,
    "flete_interno": 25, "destino": 26,
    "ganancias_pct": 29, "iibb_pct": 30, "sumar_ganancias": 31, "sumar_iibb": 32,
    "tc_oficial": 35, "tc_pago": 36, "tc_pago_efectivo": 37,
}
GASTOS_ORIGEN = [("armado_carga", "Armado de carga"), ("guia", "Guía / BL"), ("thc", "THC origen")]
GASTOS_DESTINO = [("tca", "TCA / terminal"), ("documentos", "Documentos"),
                  ("gastos_locales", "Gastos locales"), ("honorarios_despachante", "Honorarios despachante"),
                  ("flete_interno", "Flete interno a obra")]

# Columnas de la hoja Productos.
COLS = [
    ("proveedor", "Proveedor", 18, "in"), ("producto", "Producto", 28, "in"), ("sku", "SKU / código", 14, "in"),
    ("ncm", "Posición NCM", 15, "in"), ("ncm_estado", "Estado NCM", 12, "in"), ("ncm_fuente", "Fuente NCM", 22, "in"),
    ("cantidad", "Cant.", 9, "in"), ("unidad", "Unidad", 8, "in"), ("m2_por_unidad", "m² por unidad", 10, "in"),
    ("fob_unit", "FOB unit.", 12, "in"), ("fob", "FOB total", 13, "f"), ("pct_fob", "% FOB", 8, "f"),
    ("flete", "Flete prorr.", 12, "f"), ("seguro", "Seguro", 11, "f"), ("cif", "CIF (valor en aduana)", 14, "f"),
    ("derechos_pct", "Derechos %", 10, "in"), ("derechos", "Derechos", 12, "f"),
    ("estadistica_pct", "Estadística %", 10, "in"), ("estadistica", "Estadística", 12, "f"),
    ("base_iva", "Base IVA", 13, "f"),
    ("iva_pct", "IVA %", 8, "in"), ("iva", "IVA", 12, "f"),
    ("iva_adicional_pct", "IVA adic. %", 9, "in"), ("iva_adicional", "IVA adicional", 12, "f"),
    ("ganancias", "Percep. Ganancias", 12, "f"), ("iibb", "Percep. IIBB", 12, "f"),
    ("gastos", "Gastos orig.+dest. prorr.", 13, "f"),
    ("landed", "Landed neto total", 14, "f"), ("landed_unit", "Landed neto unit.", 13, "f"),
    ("landed_iva_unit", "Landed c/IVA unit.", 13, "f"), ("landed_m2", "Landed neto por m²", 13, "f"),
    ("landed_ars", "Landed neto total ARS", 15, "f"), ("landed_ars_unit", "Costo unit. en ARS", 14, "f"), ("landed_usd_efectivo_unit", "Costo unit. USD efectivo", 14, "f"),
]
C = {k: get_column_letter(i + 1) for i, (k, *_r) in enumerate(COLS)}
FILA_ENCABEZADO = 4
PCT_COLS = {"derechos_pct", "estadistica_pct", "iva_pct", "iva_adicional_pct"}


def num(v):
    """Acepta 1234.5, "1234.5", "1.234,5" o "0,5"."""
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def pct(v):
    n = num(v)
    return None if n is None else n / 100


# ---------- cálculo en Python (espejo exacto de las fórmulas del Excel) ----------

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
    out = []
    fl = d.get("flete", {})
    if num(fl.get("total")) is None and (num(fl.get("cantidad")) is None or num(fl.get("tarifa")) is None):
        out.append("Flete internacional: falta el total o la cantidad (m³ / kg) y la tarifa del forwarder.")
    if d.get("seguro_pct") in (None, ""):
        out.append("Seguro: falta el % (lo da el forwarder o la aseguradora).")
    for grupo, lista in (("gastos_origen", GASTOS_ORIGEN), ("gastos_destino", GASTOS_DESTINO)):
        for k, nombre in lista:
            if d.get(grupo, {}).get(k) in (None, ""):
                out.append(f"{nombre}: sin dato (se calcula como 0).")
    per = d.get("percepciones", {})
    for k, nombre in (("ganancias_pct", "Percepción de Ganancias"), ("iibb_pct", "Percepción de IIBB")):
        if per.get(k) in (None, ""):
            out.append(f"{nombre}: falta el % (lo confirma el despachante según la situación fiscal).")
    if not num(d.get("tipo_cambio", {}).get("oficial")):
        out.append("Tipo de cambio oficial: falta (sin él no hay valores en pesos).")
    for i, p in enumerate(d.get("productos", []), 1):
        n = p.get("producto") or f"producto {i}"
        if not num(p.get("cantidad")):
            out.append(f"{n}: falta la cantidad.")
        if num(p.get("fob_unit")) is None:
            out.append(f"{n}: falta el FOB unitario.")
        if not p.get("ncm"):
            out.append(f"{n}: falta la posición arancelaria (NCM).")
        elif (p.get("ncm_estado") or "").lower() != "confirmada":
            out.append(f"{n}: NCM {p['ncm']} sin confirmar con el despachante.")
        for k, nombre in (("derechos_pct", "derechos"), ("estadistica_pct", "estadística"),
                          ("iva_pct", "IVA"), ("iva_adicional_pct", "IVA adicional")):
            if p.get(k) in (None, ""):
                out.append(f"{n}: falta el % de {nombre}.")
    return out


# ---------- Excel ----------

def celda(ws, ref, valor=None, fmt=None, fill=None, font=F_LABEL, borde=True):
    c = ws[ref]
    if valor is not None:
        c.value = valor
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    c.font = font
    if borde:
        c.border = BORDE
    return c


def seccion(ws, fila, texto, col1="A", col2="C"):
    ws.merge_cells(f"{col1}{fila}:{col2}{fila}")
    c = ws[f"{col1}{fila}"]
    c.value, c.font, c.fill = texto, F_SECCION, FILL_SECCION
    c.alignment = Alignment(indent=1)


def dato(ws, clave, label, valor, fmt=None, nota=None, formula=False):
    f = P[clave]
    celda(ws, f"A{f}", label)
    falta = valor in (None, "") and not formula
    celda(ws, f"B{f}", valor, fmt, FILL_FORMULA if formula else (FILL_FALTA if falta else FILL_INPUT))
    if nota:
        celda(ws, f"C{f}", nota, font=F_NOTA)


def hoja_costeo(wb, d, ultima):
    ws = wb.active
    ws.title = "Costeo"
    ws.sheet_view.showGridLines = False
    for col, w in zip("ABCDEFG", (30, 18, 40, 3, 30, 18, 18)):
        ws.column_dimensions[col].width = w
    ws["A1"].value, ws["A1"].font = "COSTEO DE IMPORTACIÓN · TECNO.BUILD", F_TITULO
    ws["E1"].value, ws["E1"].font = "Uso interno. No se comparte con clientes.", F_NOTA
    ws["A2"].value, ws["A2"].font = ("Blanco = dato que cargás · amarillo = falta · gris = fórmula. "
                                     "Todo en USD salvo el tipo de cambio."), F_NOTA
    dato(ws, "referencia", "Referencia / OP", d.get("referencia"))
    dato(ws, "fecha", "Fecha", d.get("fecha"))

    fl = d.get("flete", {})
    seccion(ws, 6, "FLETE INTERNACIONAL Y SEGURO")
    tipo = {"aereo": "Aéreo", "aéreo": "Aéreo"}.get((fl.get("tipo") or "").lower(), "Marítimo")
    dato(ws, "flete_tipo", "Tipo de carga", tipo, nota="Marítimo: USD por m³ · Aéreo: USD por kg")
    dv = DataValidation(type="list", formula1='"Marítimo,Aéreo"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"B{P['flete_tipo']}")
    dato(ws, "flete_cantidad", "Cantidad (m³ o kg)", num(fl.get("cantidad")), NUM, "CBM o peso del forwarder")
    dato(ws, "flete_tarifa", "Tarifa (USD por m³ o kg)", num(fl.get("tarifa")), USD)
    celda(ws, f"A{P['flete_informado']}", "Flete total informado (opcional)")
    celda(ws, f"B{P['flete_informado']}", num(fl.get("total")), USD, FILL_INPUT)
    celda(ws, f"C{P['flete_informado']}", "Si el forwarder da un total, va acá y reemplaza cantidad × tarifa", font=F_NOTA)
    b = lambda k: f"$B${P[k]}"  # noqa: E731
    dato(ws, "flete", "Flete internacional", f'=IF({b("flete_informado")}<>"",{b("flete_informado")},'
                                               f'N({b("flete_cantidad")})*N({b("flete_tarifa")}))', USD, formula=True)
    dato(ws, "seguro_pct", "Seguro (% sobre FOB)", pct(d.get("seguro_pct")), PCT)

    seccion(ws, 14, "GASTOS EN ORIGEN (USD)")
    for k, nombre in GASTOS_ORIGEN:
        dato(ws, k, nombre, num(d.get("gastos_origen", {}).get(k)), USD)
    dato(ws, "origen", "Total origen", f"=SUM(B{P['armado_carga']}:B{P['thc']})", USD, formula=True)

    seccion(ws, 20, "GASTOS EN DESTINO (USD)")
    for k, nombre in GASTOS_DESTINO:
        dato(ws, k, nombre, num(d.get("gastos_destino", {}).get(k)), USD)
    dato(ws, "destino", "Total destino", f"=SUM(B{P['tca']}:B{P['flete_interno']})", USD, formula=True)

    per = d.get("percepciones", {})
    seccion(ws, 28, "PERCEPCIONES (sobre la base del IVA)")
    dato(ws, "ganancias_pct", "Percepción de Ganancias %", pct(per.get("ganancias_pct")), PCT, "La confirma el despachante")
    dato(ws, "iibb_pct", "Percepción de IIBB %", pct(per.get("iibb_pct")), PCT, "La confirma el despachante")
    si_no = DataValidation(type="list", formula1='"Sí,No"', allow_blank=False)
    ws.add_data_validation(si_no)
    for k, nombre, v in (("sumar_ganancias", "Sumar Ganancias al costo", per.get("sumar_ganancias_al_costo")),
                         ("sumar_iibb", "Sumar IIBB al costo", per.get("sumar_iibb_al_costo"))):
        dato(ws, k, nombre, "Sí" if v else "No", nota="No = se recupera como crédito fiscal")
        si_no.add(f"B{P[k]}")

    tc = d.get("tipo_cambio", {})
    seccion(ws, 34, "TIPO DE CAMBIO (ARS por USD)")
    dato(ws, "tc_oficial", "TC oficial", num(tc.get("oficial")), NUM, "Con este se pagan los tributos en aduana")
    celda(ws, f"A{P['tc_pago']}", "TC al que se compran los dólares")
    celda(ws, f"B{P['tc_pago']}", num(tc.get("pago")), NUM, FILL_INPUT)
    celda(ws, f"C{P['tc_pago']}", "Vacío = igual al oficial", font=F_NOTA)
    dato(ws, "tc_pago_efectivo", "TC de pago usado", f'=IF({b("tc_pago")}<>"",{b("tc_pago")},{b("tc_oficial")})',
         NUM, formula=True)

    # Resumen (como el panel lateral del costeador)
    pr = lambda k: f"Productos!${C[k]}${FILA_ENCABEZADO + 1}:${C[k]}${ultima}"  # noqa: E731
    s = lambda k: f"SUM({pr(k)})"  # noqa: E731
    r = 3
    seccion(ws, r, "RESUMEN DEL DESPACHO", "E", "F")
    filas = [
        ("FOB total", f"={s('fob')}", None),
        ("Flete internacional", f"={b('flete')}", None),
        ("Seguro", f"={s('seguro')}", None),
        ("CIF · valor en aduana", f"={s('cif')}", FILL_CLAVE),
        None,
        ("Derechos de importación", f"={s('derechos')}", None),
        ("Tasa de estadística", f"={s('estadistica')}", None),
        ("IVA", f"={s('iva')}", None),
        ("IVA adicional", f"={s('iva_adicional')}", None),
        ("Percepción Ganancias", f"={s('ganancias')}", None),
        ("Percepción IIBB", f"={s('iibb')}", None),
        None,
        ("Gastos en origen", f"={b('origen')}", None),
        ("Gastos en destino", f"={b('destino')}", None),
        None,
        ("LANDED NETO TOTAL (sin IVA)", f"={s('landed')}", FILL_CLAVE),
        ("LANDED TOTAL c/ IVA", f"={s('landed')}+{s('iva')}+{s('iva_adicional')}", FILL_CLAVE),
        ("DESEMBOLSO TOTAL", None, FILL_CLAVE),
        None,
        ("Productos en el despacho", f'=COUNTIF({pr("cantidad")},">0")', None),
    ]
    ref = {}
    for item in filas:
        r += 1
        if item is None:
            continue
        label, formula, fill = item
        ref[label] = f"$F${r}"
        if label == "DESEMBOLSO TOTAL":
            formula = (f'={ref["LANDED TOTAL c/ IVA"]}+IF({b("sumar_ganancias")}="Sí",0,{ref["Percepción Ganancias"]})'
                       f'+IF({b("sumar_iibb")}="Sí",0,{ref["Percepción IIBB"]})')
        bold = fill is not None
        celda(ws, f"E{r}", label, font=F_TOTAL if bold else F_LABEL)
        celda(ws, f"F{r}", formula, "0" if label.startswith("Productos") else USD, fill or FILL_FORMULA,
              F_TOTAL if bold else F_LABEL)
    r += 1
    celda(ws, f"E{r}", "Desembolso = todo lo que sale de caja, incluidos IVA y percepciones que después se recuperan.",
          font=F_NOTA, borde=False)
    r += 2
    seccion(ws, r, "EN PESOS", "E", "F")
    r += 1
    celda(ws, f"E{r}", "Landed neto en ARS")
    celda(ws, f"F{r}", f'=IF({b("tc_oficial")}="","",SUM({pr("landed_ars")}))', ARS, FILL_FORMULA)
    ars_ref = f"F{r}"
    r += 1
    celda(ws, f"E{r}", "Landed neto en USD efectivo")
    celda(ws, f"F{r}", f'=IF({b("tc_oficial")}="","",{ars_ref}/{b("tc_pago_efectivo")})', USD, FILL_FORMULA)
    r += 1
    celda(ws, f"E{r}", "Tributos en pesos al TC oficial; el resto, al TC de pago.", font=F_NOTA, borde=False)
    ws.freeze_panes = "A3"


def hoja_productos(wb, d, ultima):
    ws = wb.create_sheet("Productos")
    ws.sheet_view.showGridLines = False
    ws["A1"].value, ws["A1"].font = "PRODUCTOS DEL DESPACHO", F_TITULO
    ws["A2"].value, ws["A2"].font = ("Una fila por producto. Los gastos comunes se prorratean por % de FOB. "
                                     "Porcentajes de cada NCM: buscados por Claude, a confirmar con el despachante."), F_NOTA
    for i, (k, titulo, ancho, tipo) in enumerate(COLS, 1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = ancho
        c = ws.cell(FILA_ENCABEZADO, i, titulo)
        c.font = F_SECCION
        c.fill = PatternFill("solid", fgColor=NARANJA if k in ("landed", "landed_unit", "landed_iva_unit") else CARBON)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[FILA_ENCABEZADO].height = 32

    cp = lambda k: f"Costeo!$B${P[k]}"  # noqa: E731
    rango = lambda k: f"${C[k]}${FILA_ENCABEZADO + 1}:${C[k]}${ultima}"  # noqa: E731
    prods = d.get("productos", [])
    for fila in range(FILA_ENCABEZADO + 1, ultima + 1):
        p = prods[fila - FILA_ENCABEZADO - 1] if fila - FILA_ENCABEZADO - 1 < len(prods) else {}
        x = lambda k: f"{C[k]}{fila}"  # noqa: E731
        vacio = f'IF(N({x("cantidad")})=0,"",'
        trib = (f'({x("derechos")}+{x("estadistica")}+IF({cp("sumar_ganancias")}="Sí",{x("ganancias")},0)'
                f'+IF({cp("sumar_iibb")}="Sí",{x("iibb")},0))')
        f = {
            "fob": f'={vacio}{x("cantidad")}*N({x("fob_unit")}))',
            "pct_fob": f'={vacio}IF(SUM({rango("fob")})=0,0,{x("fob")}/SUM({rango("fob")})))',
            "flete": f'={vacio}{x("pct_fob")}*{cp("flete")})',
            "seguro": f'={vacio}{x("fob")}*N({cp("seguro_pct")}))',
            "cif": f'={vacio}{x("fob")}+{x("flete")}+{x("seguro")})',
            "derechos": f'={vacio}{x("cif")}*N({x("derechos_pct")}))',
            "estadistica": f'={vacio}{x("cif")}*N({x("estadistica_pct")}))',
            "base_iva": f'={vacio}{x("cif")}+{x("derechos")}+{x("estadistica")})',
            "iva": f'={vacio}{x("base_iva")}*N({x("iva_pct")}))',
            "iva_adicional": f'={vacio}{x("base_iva")}*N({x("iva_adicional_pct")}))',
            "ganancias": f'={vacio}{x("base_iva")}*N({cp("ganancias_pct")}))',
            "iibb": f'={vacio}{x("base_iva")}*N({cp("iibb_pct")}))',
            "gastos": f'={vacio}{x("pct_fob")}*({cp("origen")}+{cp("destino")}))',
            "landed": (f'={vacio}{x("fob")}+{x("flete")}+{x("seguro")}+{x("derechos")}+{x("estadistica")}+{x("gastos")}'
                       f'+IF({cp("sumar_ganancias")}="Sí",{x("ganancias")},0)+IF({cp("sumar_iibb")}="Sí",{x("iibb")},0))'),
            "landed_unit": f'={vacio}{x("landed")}/{x("cantidad")})',
            "landed_iva_unit": f'={vacio}({x("landed")}+{x("iva")}+{x("iva_adicional")})/{x("cantidad")})',
            "landed_m2": f'=IF(OR(N({x("cantidad")})=0,N({x("m2_por_unidad")})=0),"",'
                         f'{x("landed")}/({x("cantidad")}*{x("m2_por_unidad")}))',
            "landed_ars": (f'=IF(OR(N({x("cantidad")})=0,{cp("tc_oficial")}=""),"",'
                           f'({x("landed")}-{trib})*{cp("tc_pago_efectivo")}+{trib}*{cp("tc_oficial")})'),
            "landed_ars_unit": f'=IF({x("landed_ars")}="","",{x("landed_ars")}/{x("cantidad")})',
            "landed_usd_efectivo_unit": f'=IF({x("landed_ars_unit")}="","",{x("landed_ars_unit")}/{cp("tc_pago_efectivo")})',
        }
        for i, (k, _t, _w, tipo) in enumerate(COLS, 1):
            c = ws.cell(fila, i)
            c.border, c.font = BORDE, F_LABEL
            if tipo == "in":
                v = p.get(k)
                if k in PCT_COLS:
                    v = pct(v)
                elif k in ("cantidad", "fob_unit", "m2_por_unidad"):
                    v = num(v)
                c.value = v
                c.fill = FILL_FALTA if (p and v in (None, "") and k in PCT_COLS | {"ncm", "fob_unit"}) else FILL_INPUT
            else:
                c.value = f[k]
                c.fill = FILL_CLAVE if k in ("landed", "landed_unit", "landed_iva_unit") else FILL_FORMULA
            c.number_format = (PCT if k in PCT_COLS or k == "pct_fob" else ARS if k in ("landed_ars", "landed_ars_unit")
                               else NUM if k in ("cantidad", "m2_por_unidad") else "@" if k in ("ncm", "sku")
                               else USD if tipo == "f" or k == "fob_unit" else "General")
    t = ultima + 1
    ws.cell(t, 1, "TOTAL").font = F_TOTAL
    for k in ("fob", "flete", "seguro", "cif", "derechos", "estadistica", "base_iva", "iva", "iva_adicional",
              "ganancias", "iibb", "gastos", "landed"):
        c = ws[f"{C[k]}{t}"]
        c.value, c.number_format, c.font, c.fill, c.border = f"=SUM({rango(k)})", USD, F_TOTAL, FILL_CLAVE, BORDE
    ws.freeze_panes = ws[f"C{FILA_ENCABEZADO + 1}"]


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
    ultima = FILA_ENCABEZADO + max(len(d.get("productos", [])) + 20, 30)
    wb = Workbook()
    hoja_costeo(wb, d, ultima)
    hoja_productos(wb, d, ultima)
    base = os.path.join(a.salida, f"Costeo-{nombre_archivo(d.get('referencia'))}")
    wb.save(base + ".xlsx")

    t, filas = calcular(d)
    falta = faltantes(d)
    with open(base + "-faltantes.md", "w", encoding="utf-8") as fh:
        fh.write(f"# Faltantes · {d.get('referencia') or 'costeo'}\n\n")
        fh.write("\n".join(f"- {x}" for x in falta) if falta else "Nada pendiente.")
        fh.write("\n")

    print(f"Excel: {base}.xlsx")
    print(f"Faltantes: {base}-faltantes.md ({len(falta)})")
    print("\nRESUMEN")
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
