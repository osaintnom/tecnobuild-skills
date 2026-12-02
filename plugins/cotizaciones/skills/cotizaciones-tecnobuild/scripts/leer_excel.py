"""Lee el Excel modelo de cotización TECNO.BUILD y lo valida.

Devuelve un diccionario con los datos y una lista de avisos (faltantes,
valores por defecto usados, inconsistencias). No inventa datos: si algo
falta queda como None y se reporta.
"""
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

import openpyxl

FORMATOS_SOPORTADOS = {"2.0", "2.1"}

DEFAULTS_CONDICIONES = {
    "anticipo_plazo": "Para confirmar la operación.",
    "anticipo_monto": "50 %",
    "plazo_total": "120 días",
    "etapa_1": "Producción | 30 días",
    "etapa_2": "Aduana China | 10 días",
    "etapa_3": "Flete marítimo | 60 días",
    "etapa_4": "Aduana Argentina | 10 días",
    "lugar": "AMBA · puesto en obra",
    "validez": "20 días",
    "flete": "Sí",
    "instalacion": "No",
    "iva": "Netos, sin IVA",
    "medidas": "Las medidas son las establecidas en los planos del proyecto.",
}


def _txt(v):
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return s or None


def _dec(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        if isinstance(v, str):
            v = v.replace("USD", "").replace(" ", "")
            # admite 1.845,53 y 1845.53
            if "," in v:
                v = v.replace(".", "").replace(",", ".")
        return Decimal(str(v)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise ValueError(f"No es un número: {v!r}")


def _nombrados(wb):
    """Campos con nombre definido 'tb_*' (Datos y Condiciones)."""
    out = {}
    for nombre, dn in wb.defined_names.items():
        if not nombre.startswith("tb_"):
            continue
        for hoja, celda in dn.destinations:
            out[nombre[3:]] = wb[hoja][celda.replace("$", "")].value
    return out


def _bloques(ws):
    """Filas de inicio de cada bloque de la hoja Cotización, según el rótulo de la columna A."""
    marcas = {}
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, 1).value
        if isinstance(v, str):
            for clave, pref in (("opciones", "2."), ("incluye", "3."), ("items", "4.")):
                if v.strip().startswith(pref):
                    marcas[clave] = r
    return marcas


PLANO_RE = re.compile(r"^(?P<archivo>.*?)(?:\s+p(?:ag|ág)?\.?\s*(?P<pag>\d+))?\s*(?:\[(?P<rec>[^\]]*)\])?\s*$", re.I)


def parsear_plano(texto):
    """'ARCHIVO p2 [7, 8, 47, 51]' -> (archivo, 2, '7, 8, 47, 51')"""
    if not texto:
        return None, 1, None
    m = PLANO_RE.match(str(texto).strip())
    archivo = (m.group("archivo") or "").strip() if m else str(texto).strip()
    pag = int(m.group("pag")) if m and m.group("pag") else 1
    rec = m.group("rec").strip() if m and m.group("rec") else None
    return archivo or None, pag, rec


def leer(ruta):
    wb = openpyxl.load_workbook(ruta, data_only=False)
    avisos = []  # (tipo, mensaje) tipo: falta | defecto | error | aviso
    if "Cotización" not in wb.sheetnames:
        raise ValueError("Falta la hoja 'Cotización'. ¿Es el Excel modelo de TECNO.BUILD?")
    ws = wb["Cotización"]
    campos = _nombrados(wb)
    if not campos:
        raise ValueError("El Excel no tiene los campos del modelo TECNO.BUILD (versión 2). Usá la plantilla actual.")

    cot = {k: _txt(campos.get(k)) for k in ["version_formato", "numero", "version", "fecha", "categoria", "mostrar_precios",
                                            "anexo_planos", "tipo_cambio", "fecha_tipo_cambio", "cliente", "obra", "quien_cotiza",
                                            "email", "telefono", "descripcion_portada", "titulo_portada"]}
    if cot.get("version_formato") not in FORMATOS_SOPORTADOS:
        avisos.append(("aviso", f"Versión de formato del Excel: {cot.get('version_formato')}. La skill espera {', '.join(sorted(FORMATOS_SOPORTADOS))}."))
    obligatorios = {"numero": "N° de cotización", "fecha": "Fecha", "cliente": "Cliente", "obra": "Obra / dirección",
                    "quien_cotiza": "Quién cotiza", "email": "Email", "descripcion_portada": "Descripción de portada"}
    for k, label in obligatorios.items():
        if not cot.get(k):
            avisos.append(("falta", f"{label}: vacío."))
    if cot.get("numero") and cot["numero"].isdigit():
        cot["numero"] = cot["numero"].zfill(4)
    tc = None
    if cot.get("tipo_cambio"):
        try:
            tc = _dec(cot["tipo_cambio"])
        except ValueError as e:
            avisos.append(("error", f"Tipo de cambio: {e}"))
    else:
        avisos.append(("falta", "Tipo de cambio: vacío. La cotización se muestra solo en USD."))
    if tc and not cot.get("fecha_tipo_cambio"):
        avisos.append(("falta", "Fecha del tipo de cambio: vacía."))
    cot["tipo_cambio"] = tc
    modo = cot.get("mostrar_precios") or "Por ítem"
    if modo not in ("Por ítem", "Solo total"):
        avisos.append(("error", f"Precios: '{modo}' no es válido (usar 'Por ítem' o 'Solo total')."))
        modo = "Por ítem"
    cot["mostrar_precios"] = modo
    cot["anexo_planos"] = (cot.get("anexo_planos") or "No") == "Sí"

    marcas = _bloques(ws)
    for k in ("opciones", "items"):
        if k not in marcas:
            raise ValueError(f"No encuentro el bloque '{k}' en la hoja Cotización. ¿Se borró el rótulo de la columna A?")

    # 2. Opciones
    opciones = []
    fin_op = marcas.get("incluye", marcas["items"])
    for r in range(marcas["opciones"] + 2, fin_op):
        n, nombre_, material, aclaracion, total = (ws.cell(r, 1).value, ws.cell(r, 2).value, ws.cell(r, 4).value,
                                                   ws.cell(r, 8).value, ws.cell(r, 9).value)
        if not (nombre_ or material):
            continue
        try:
            total = _dec(total)
        except ValueError as e:
            avisos.append(("error", f"Opción {n}: total {e}"))
            total = None
        opciones.append({"n": int(n) if n else len(opciones) + 1, "nombre": _txt(nombre_), "material": _txt(material),
                         "aclaracion": _txt(aclaracion), "total_global": total, "items": [], "incluye": []})
    if not opciones:
        raise ValueError("El bloque Opciones está vacío: tiene que haber al menos una opción.")
    por_n = {o["n"]: o for o in opciones}

    # 3. Qué incluye
    if "incluye" in marcas:
        for r in range(marcas["incluye"] + 2, marcas["items"]):
            op, titulo, desc = ws.cell(r, 1).value, ws.cell(r, 2).value, ws.cell(r, 5).value
            if not titulo:
                continue
            destino = opciones if (op is None or str(op).strip().lower() == "todas") else [por_n.get(int(op))]
            for o in destino:
                if o:
                    o["incluye"].append({"titulo": _txt(titulo), "descripcion": _txt(desc)})

    # 4. Ítems
    numeracion = {}
    for r in range(marcas["items"] + 2, ws.max_row + 1):
        v = lambda c: ws.cell(r, c).value  # noqa: E731
        op, codigo, nombre_, ubic, medidas, cant, esp, plano, precio = (v(1), v(2), v(3), v(4), v(5), v(6), v(7), v(8), v(9))
        img_prov = _txt(v(14))
        if not nombre_ and not medidas and not cant:
            continue
        try:
            op = int(op) if op not in (None, "") else 1
        except ValueError:
            avisos.append(("error", f"Ítems fila {r}: opción '{op}' no es un número."))
            continue
        if op not in por_n:
            avisos.append(("error", f"Ítems fila {r}: la opción {op} no existe en el bloque Opciones."))
            continue
        try:
            precio = _dec(precio)
        except ValueError as e:
            avisos.append(("error", f"Ítems fila {r} ({nombre_}): precio {e}"))
            precio = None
        try:
            cant = int(Decimal(str(cant))) if cant not in (None, "") else None
        except InvalidOperation:
            avisos.append(("error", f"Ítems fila {r} ({nombre_}): cantidad no numérica ({cant!r})."))
            cant = None
        p_arch, p_pag, p_rec = parsear_plano(plano)
        numeracion[op] = numeracion.get(op, 0) + 1
        it = {"fila": r, "item": numeracion[op], "codigo": _txt(codigo), "nombre": _txt(nombre_), "ubicacion": _txt(ubic),
              "medidas": _txt(medidas), "cantidad": cant,
              "especificaciones": [l.strip() for l in (str(esp).splitlines() if esp else []) if l.strip()],
              "plano_archivo": p_arch, "plano_pagina": p_pag, "plano_recorte": p_rec, "precio": precio, "imagen_proveedor": img_prov}
        etiqueta = f"Opción {op} · {it['nombre'] or 'ítem sin nombre'}"
        if not it["nombre"]:
            avisos.append(("falta", f"Ítems fila {r}: sin nombre."))
        if not it["medidas"]:
            avisos.append(("falta", f"{etiqueta}: sin medidas."))
        if cant is None:
            avisos.append(("falta", f"{etiqueta}: sin cantidad."))
        if modo == "Por ítem" and precio is None:
            avisos.append(("falta", f"{etiqueta}: sin precio unitario → 'A definir'."))
        if p_arch and not p_rec:
            avisos.append(("aviso", f"{etiqueta}: plano sin recorte; se muestra la página entera. Podés proponer un recorte."))
        por_n[op]["items"].append(it)

    for o in opciones:
        if not o["items"]:
            avisos.append(("falta", f"Opción {o['n']} ({o['nombre']}): no tiene ítems."))
        if modo == "Solo total" and o["total_global"] is None:
            avisos.append(("falta", f"Opción {o['n']}: 'Solo total' pero sin Total USD en Opciones → 'A definir'."))

    # Condiciones (hoja Configuración)
    cond = {}
    for k, d in DEFAULTS_CONDICIONES.items():
        val = _txt(campos.get(k))
        if val is None:
            cond[k] = d
            avisos.append(("defecto", f"Condición '{k}' vacía: se usó el valor por defecto ({d})."))
        else:
            cond[k] = val
    etapas = []
    for k in ["etapa_1", "etapa_2", "etapa_3", "etapa_4", "etapa_5"]:
        val = _txt(campos.get(k)) if k == "etapa_5" else cond.get(k)
        if val:
            nombre_e, _, dur = val.partition("|")
            etapas.append({"nombre": nombre_e.strip(), "duracion": dur.strip()})
    cond["etapas"] = etapas
    return {"cotizacion": cot, "opciones": opciones, "condiciones": cond}, avisos


def calcular(datos):
    """Calcula totales con las reglas fijas. Agrega a cada opción: subtotal, redondeo, total, total_ars."""
    tc = datos["cotizacion"]["tipo_cambio"]
    modo = datos["cotizacion"]["mostrar_precios"]
    for o in datos["opciones"]:
        o["completo"] = True
        if modo == "Por ítem":
            sub = Decimal("0")
            for it in o["items"]:
                if it["precio"] is None or it["cantidad"] is None:
                    it["total"] = None
                    o["completo"] = False
                else:
                    it["total"] = (it["precio"] * it["cantidad"]).quantize(Decimal("0.01"))
                    sub += it["total"]
            o["subtotal"] = sub if o["completo"] else None
        else:
            o["subtotal"] = o["total_global"]
            o["completo"] = o["total_global"] is not None
        if o["subtotal"] is not None:
            o["total"] = o["subtotal"].quantize(Decimal("1"), ROUND_HALF_UP)
            o["redondeo"] = o["total"] - o["subtotal"]
            o["total_ars"] = (o["total"] * tc).quantize(Decimal("1"), ROUND_HALF_UP) if tc else None
        else:
            o["total"] = o["redondeo"] = o["total_ars"] = None
    return datos
