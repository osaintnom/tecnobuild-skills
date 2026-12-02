"""Crea un Excel modelo TECNO.BUILD v2.1 completado a partir de un JSON (para cuando el pedido llega como texto).

Uso: python3 plantilla_excel.py datos.json salida.xlsx

Formato del JSON (todas las claves son opcionales salvo opciones e items):
{
  "cot": {"numero": "0010", "fecha": "18.11.2026", "categoria": "Muebles", "mostrar_precios": "Por ítem",
          "anexo_planos": "Sí", "tipo_cambio": 1570, "fecha_tipo_cambio": "", "cliente": "", "obra": "",
          "quien_cotiza": "", "email": "", "telefono": "", "descripcion_portada": "", "titulo_portada": ""},
  "opciones": [{"nombre": "", "material": "", "aclaracion": "", "total": null}],
  "incluye": [{"opcion": "Todas", "titulo": "", "descripcion": ""}],
  "items": [{"op": 1, "codigo": "", "nombre": "", "ubicacion": "", "medidas": "", "cant": 1,
             "esp": "Clave: valor\nOtra línea", "plano": "ARCHIVO p1 [x0, y0, x1, y1]", "precio": null}],
  "cond": {"anticipo_monto": "50 %"}
}
Nunca completes precios, medidas ni cantidades que no te hayan dado: dejalos en null.
"""
import os

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

VERSION = "2.1"

CARBON, HUESO, NARANJA, GRIS = "1C1C1C", "FAFAF5", "D16B21", "66655F"
BLANCO = PatternFill("solid", fgColor="FFFFFF")
GRIS_F = PatternFill("solid", fgColor="EDEBE3")
FORM = PatternFill("solid", fgColor="F4E3D3")
FONDO = PatternFill("solid", fgColor=HUESO)
CAB = PatternFill("solid", fgColor=CARBON)
L = Side(style="thin", color="DCDAD1")
BOX = Border(top=L, bottom=L, left=L, right=L)
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)  # noqa: E731
WRAP = Alignment(wrap_text=True, vertical="top")

CATEGORIAS = ["Muebles", "Aberturas", "Pisos y revestimientos", "Puertas", "Cocinas", "Baños", "Otro"]
ANCHOS = {"A": 7, "B": 9, "C": 28, "D": 20, "E": 34, "F": 7, "G": 42, "H": 30, "I": 15, "J": 15, "K": 2, "L": 16, "M": 16, "N": 26}
N_OPCIONES, N_INCLUYE, N_ITEMS = 4, 8, 40


def nombre(wb, ws, clave, celda):
    wb.defined_names[f"tb_{clave}"] = DefinedName(f"tb_{clave}", attr_text=f"'{ws.title}'!${celda[0]}${celda[1:]}")


def lista(ws, rango, valores):
    dv = DataValidation(type="list", formula1='"' + ",".join(valores) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(rango)


def seccion(ws, fila, texto, nota=None):
    c = ws.cell(row=fila, column=1, value=texto)
    c.font = F(bold=True, size=11, color=NARANJA)
    if nota:
        n = ws.cell(row=fila, column=3, value=nota)
        n.font = F(size=9, italic=True, color=GRIS)


def encabezado(ws, fila, celdas):
    """celdas: lista de (rango, texto, ayuda)"""
    for rango, texto, ayuda in celdas:
        ini = rango.split(":")[0]
        if ":" in rango:
            ws.merge_cells(f"{rango.split(':')[0]}{fila}:{rango.split(':')[1]}{fila}")
        c = ws[f"{ini}{fila}"]
        c.value, c.fill, c.font = texto, CAB, F(bold=True, color=HUESO, size=9)
        c.alignment = Alignment(vertical="center", wrap_text=True)
        if ayuda:
            c.comment = Comment(ayuda, "TECNO.BUILD")
    ws.row_dimensions[fila].height = 22


def campo(wb, ws, fila, rango, etiqueta, clave, valor=None, ayuda=None, fill=BLANCO):
    """Etiqueta arriba (fila) y valor abajo (fila+1)."""
    ini, fin = (rango.split(":") + [rango])[:2]
    if ini != fin:
        ws.merge_cells(f"{ini}{fila}:{fin}{fila}")
        ws.merge_cells(f"{ini}{fila + 1}:{fin}{fila + 1}")
    e = ws[f"{ini}{fila}"]
    e.value, e.font = etiqueta, F(size=8, color=GRIS)
    if ayuda:
        e.comment = Comment(ayuda, "TECNO.BUILD")
    v = ws[f"{ini}{fila + 1}"]
    v.value, v.fill, v.font, v.alignment = valor, fill, F(size=11), Alignment(vertical="center", wrap_text=True)
    for col in range(ord(ini), ord(fin) + 1):
        ws[f"{chr(col)}{fila + 1}"].border = BOX
        ws[f"{chr(col)}{fila + 1}"].fill = fill
    nombre(wb, ws, clave, f"{ini}{fila + 1}")
    return f"{ini}{fila + 1}"


def construir(d=None):
    d = d or {}
    c, ops, inc, its, cond = d.get("cot", {}), d.get("opciones", []), d.get("incluye", []), d.get("items", []), d.get("cond", {})
    wb = Workbook()
    ws = wb.active
    ws.title = "Cotización"
    ws.sheet_properties.tabColor = NARANJA
    for col, w in ANCHOS.items():
        ws.column_dimensions[col].width = w
    ws.sheet_view.showGridLines = False

    ws["A1"] = "TECNO.BUILD · COTIZACIÓN"
    ws["A1"].font = F(bold=True, size=16)
    ws["G1"] = f"Excel modelo v{VERSION} · completá lo blanco · gris = uso interno · naranja claro = fórmula"
    ws["G1"].font = F(size=8, color=GRIS)
    ws["M1"] = VERSION
    ws["M1"].font = F(size=8, color="BBBBBB")
    nombre(wb, ws, "version_formato", "M1")

    # 1. DATOS
    seccion(ws, 3, "1. DATOS")
    campo(wb, ws, 4, "A:B", "N° de cotización", "numero", c.get("numero"), "4 dígitos. La próxima es la que sigue en el registro.")
    campo(wb, ws, 4, "C", "Versión", "version", c.get("version"), "Vacío si es la primera. Correcciones: v1, v2…")
    campo(wb, ws, 4, "D", "Fecha", "fecha", c.get("fecha"), "DD.MM.AAAA")
    v = campo(wb, ws, 4, "E", "Categoría", "categoria", c.get("categoria"))
    lista(ws, v, CATEGORIAS)
    v = campo(wb, ws, 4, "F:G", "Precios", "mostrar_precios", c.get("mostrar_precios", "Por ítem"), "'Por ítem': precio unitario en cada fila. 'Solo total': un total por opción.")
    lista(ws, v, ["Por ítem", "Solo total"])
    v = campo(wb, ws, 4, "H", "Anexo de planos", "anexo_planos", c.get("anexo_planos", "Sí"), "'Sí' agrega una página con los planos grandes, si hay planos.")
    lista(ws, v, ["Sí", "No"])
    campo(wb, ws, 4, "I", "Tipo de cambio", "tipo_cambio", c.get("tipo_cambio"), "ARS por USD. Vacío = sin pesos.")
    campo(wb, ws, 4, "J", "Fecha T.C.", "fecha_tipo_cambio", c.get("fecha_tipo_cambio"), "DD.MM.AAAA")
    campo(wb, ws, 6, "A:B", "Cliente", "cliente", c.get("cliente"))
    campo(wb, ws, 6, "C:E", "Obra / dirección", "obra", c.get("obra"))
    campo(wb, ws, 6, "F:G", "Quién cotiza", "quien_cotiza", c.get("quien_cotiza"))
    campo(wb, ws, 6, "H", "Email", "email", c.get("email"), "Va en el pie de página.")
    campo(wb, ws, 6, "I:J", "Teléfono / WhatsApp (opcional)", "telefono", c.get("telefono"))
    campo(wb, ws, 8, "A:J", "Descripción de portada", "descripcion_portada", c.get("descripcion_portada"), "Una o dos frases sobre qué se cotiza.")
    ws.row_dimensions[9].height = 30
    campo(wb, ws, 10, "A:J", "Título de portada (opcional, si queda vacío: 'Cotización para {cliente}.')", "titulo_portada", c.get("titulo_portada"))

    # 2. OPCIONES
    f0 = 13
    seccion(ws, f0, "2. OPCIONES", "Una fila por opción. Si hay una sola propuesta, completá solo la 1.")
    encabezado(ws, f0 + 1, [("A", "N°", None), ("B:C", "Nombre", "Ej. Plywood · multilaminado"),
                             ("D:G", "Material / descripción corta", "Aparece debajo del título de la opción."),
                             ("H", "Aclaración (opcional)", None), ("I:J", "Total USD (solo si 'Solo total')", None)])
    for i in range(N_OPCIONES):
        r = f0 + 2 + i
        o = ops[i] if i < len(ops) else {}
        for rng in ["B:C", "D:G", "I:J"]:
            a, b = rng.split(":")
            ws.merge_cells(f"{a}{r}:{b}{r}")
        vals = {"A": i + 1, "B": o.get("nombre"), "D": o.get("material"), "H": o.get("aclaracion"), "I": o.get("total")}
        for col in "ABCDEFGHIJ":
            cell = ws[f"{col}{r}"]
            cell.border, cell.fill, cell.font, cell.alignment = BOX, BLANCO, F(), WRAP
            if col in vals:
                cell.value = vals[col]
        ws[f"I{r}"].number_format = "#,##0.00"
        ws[f"A{r}"].font = F(bold=True)

    # 3. QUÉ INCLUYE
    f1 = f0 + 2 + N_OPCIONES + 1
    seccion(ws, f1, "3. QUÉ INCLUYE (opcional)", "Diferenciales. Opción 'Todas' = se repite en cada opción. Vacío = no se muestra.")
    encabezado(ws, f1 + 1, [("A", "Opción", "'Todas' o el N° de opción."), ("B:D", "Título", None), ("E:J", "Descripción", None)])
    for i in range(N_INCLUYE):
        r = f1 + 2 + i
        x = inc[i] if i < len(inc) else {}
        ws.merge_cells(f"B{r}:D{r}")
        ws.merge_cells(f"E{r}:J{r}")
        for col in "ABCDEFGHIJ":
            cell = ws[f"{col}{r}"]
            cell.border, cell.fill, cell.font = BOX, BLANCO, F()
        ws[f"A{r}"].value, ws[f"B{r}"].value, ws[f"E{r}"].value = x.get("opcion"), x.get("titulo"), x.get("descripcion")
    lista(ws, f"A{f1 + 2}:A{f1 + 1 + N_INCLUYE}", ["Todas", "1", "2", "3", "4"])

    # 4. ÍTEMS
    f2 = f1 + 2 + N_INCLUYE + 1
    seccion(ws, f2, "4. ÍTEMS", "Una fila por producto y por opción. Si un producto está en 2 opciones, va 2 veces. Agregá filas al final si hace falta.")
    encabezado(ws, f2 + 1, [
        ("A", "Op.", "N° de opción (1, 2…)."), ("B", "Código", "Opcional. Ej. V1, CE-01."), ("C", "Nombre", None),
        ("D", "Ubicación", "Opcional. Ej. Showroom, Dormitorio."), ("E", "Medidas (cm)", "Ej. 270 × 205 alto · 2 hojas corredizas"),
        ("F", "Cant.", None), ("G", "Especificaciones", "Una por línea (Alt+Enter). 'Clave: valor' se muestra como fila de la ficha."),
        ("H", "Plano", "Opcional. Archivo y página: 'COCINAS-A p1'. Recorte opcional en %: 'COCINAS-A p1 [7, 8, 47, 51]'."),
        ("I", "Precio unit. USD", "Con centavos. Vacío = 'A definir'."), ("J", "Total USD", "Fórmula de control. No tocar."),
        ("L", "Cód. fábrica", "Uso interno (Skill A). No se muestra al cliente."), ("M", "Costo prov. USD", "Uso interno (Skill A). Unitario tal cual lo cotiza el proveedor. No se muestra al cliente."),
        ("N", "Imagen proveedor", "Uso interno (Skill A). Archivo de imagen del proveedor. Se usa solo si el ítem no tiene plano.")])
    ws[f"L{f2}"] = "USO INTERNO"
    ws[f"L{f2}"].font = F(size=8, bold=True, color=GRIS)
    n = max(N_ITEMS, len(its) + 10)
    for i in range(n):
        r = f2 + 2 + i
        it = its[i] if i < len(its) else {}
        vals = {"A": it.get("op"), "B": it.get("codigo"), "C": it.get("nombre"), "D": it.get("ubicacion"), "E": it.get("medidas"),
                "F": it.get("cant"), "G": it.get("esp"), "H": it.get("plano"), "I": it.get("precio"), "L": it.get("cod_fab"), "M": it.get("costo"), "N": it.get("img_prov")}
        for col in "ABCDEFGHIJLMN":
            cell = ws[f"{col}{r}"]
            cell.border, cell.font, cell.alignment = BOX, F(), WRAP
            cell.fill = GRIS_F if col in "LMN" else (FORM if col == "J" else BLANCO)
            if col in vals:
                cell.value = vals[col]
        ws[f"J{r}"] = f'=IF(OR(F{r}="",I{r}=""),"",F{r}*I{r})'
        for col in "IJM":
            ws[f"{col}{r}"].number_format = "#,##0.00"
    ws.column_dimensions.group("L", "N", hidden=False, outline_level=1)
    ws[f"A{f2 + 2 + n}"] = "Totales: los calcula la skill (suma exacta, redondeo a unidades y pesos). La columna Total USD es solo de control."
    ws[f"A{f2 + 2 + n}"].font = F(size=8, italic=True, color=GRIS)
    ws.freeze_panes = None
    ws.print_options.horizontalCentered = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.paperSize = ws.PAPERSIZE_A4

    # ---------------- Configuración
    cf = wb.create_sheet("Configuración")
    cf.sheet_view.showGridLines = False
    cf.column_dimensions["A"].width = 30
    cf.column_dimensions["B"].width = 62
    cf.column_dimensions["C"].width = 54
    cf["A1"] = "CONFIGURACIÓN"
    cf["A1"].font = F(bold=True, size=16)
    guia = [
        "Cómo se usa",
        "1. En la hoja Cotización completá, de arriba hacia abajo: Datos, Opciones, Qué incluye (opcional) e Ítems.",
        "2. En Claude: adjuntá este Excel y los planos (si hay) y escribí \"armá la cotización\".",
        "3. Recibís el PDF, la versión para Figma y la lista de lo que faltó o se asumió.",
        "Colores: blanco = lo completás vos · gris = uso interno (nunca se muestra al cliente) · naranja claro = fórmula.",
        "Reglas: precios en USD con centavos (vacío = 'A definir') · medidas en cm · la skill suma, redondea a unidades y pasa a pesos.",
        "Las condiciones de abajo son los valores por defecto. Cambialas solo si esta cotización es distinta.",
    ]
    for i, t in enumerate(guia, start=3):
        cf.cell(row=i, column=1, value=t).font = F(bold=(i == 3), size=10)
    fila = 3 + len(guia) + 1
    cf.cell(row=fila, column=1, value="CONDICIONES").font = F(bold=True, size=11, color=NARANJA)
    filas_cond = [
        ("anticipo_plazo", "Plazos del anticipo", "Para confirmar la operación.", None),
        ("anticipo_monto", "Monto del anticipo", "50 %", None),
        ("plazo_total", "Plazo de entrega", "120 días", "De punta a punta."),
        ("etapa_1", "Etapa 1", "Producción | 30 días", "Nombre | duración. Se dibujan como línea de tiempo."),
        ("etapa_2", "Etapa 2", "Aduana China | 10 días", None),
        ("etapa_3", "Etapa 3", "Flete marítimo | 60 días", None),
        ("etapa_4", "Etapa 4", "Aduana Argentina | 10 días", None),
        ("etapa_5", "Etapa 5 (opcional)", None, None),
        ("lugar", "Lugar de entrega", "AMBA · puesto en obra", "Lo que va antes de '·' es el lugar; lo de después, la aclaración."),
        ("validez", "Validez", "20 días", None),
        ("flete", "Incluye flete hasta obra", "Sí", None),
        ("instalacion", "Incluye instalación", "No", None),
        ("iva", "Valores", "Netos, sin IVA", None),
        ("medidas", "Aclaración de medidas", "Las medidas son las establecidas en los planos del proyecto.", None),
    ]
    for i, (k, lab, defecto, ayuda) in enumerate(filas_cond, start=fila + 1):
        cf.cell(row=i, column=1, value=lab).font = F(bold=True)
        v = cf.cell(row=i, column=2, value=cond.get(k, defecto))
        v.fill, v.border, v.font = BLANCO, BOX, F()
        if ayuda:
            cf.cell(row=i, column=3, value=ayuda).font = F(size=9, color=GRIS)
        nombre(wb, cf, k, f"B{i}")
        if k in ("flete", "instalacion"):
            lista(cf, f"B{i}", ["Sí", "No"])
    for row in cf.iter_rows(min_row=1, max_row=fila + len(filas_cond) + 1):
        for cell in row:
            if cell.fill is None or cell.fill.fgColor.rgb in (None, "00000000"):
                pass
    return wb


if __name__ == "__main__":
    import json
    import sys

    datos = json.load(open(sys.argv[1], encoding="utf-8"))
    construir(datos).save(sys.argv[2])
    print("Excel creado:", sys.argv[2])
