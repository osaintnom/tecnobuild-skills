#!/usr/bin/env python3
"""Arma el pedido de cotización (RFQ) al proveedor: página 1 fija + Anexo del cliente traducido.

Uso:
    python3 armar_pedido.py pedido.json [--salida CARPETA] [--solo-anexo]

Página 1 (template fijo, igual para todos los rubros): [PROJECT NAME] · [CITY], rubro, referencia,
fecha, Reply before, Remarks con las 8 General rules (inglés + chino) y el recuadro Specific rules
EN BLANCO (lo completa TECNO.BUILD a mano; el script nunca escribe ahí).

Página 2 en adelante: Anexo A.1, A.2… con los planos y planillas del cliente traducidos al inglés
con el glosario fijo (references/glosario.json). Ningún dato se altera: el script controla que cada
número de cada celda sea idéntico al original y que los subtotales cierren.

Salida:
    OP-XXXX RFQ.pdf               página 1 + Anexo (un solo PDF)
    OP-XXXX email.txt             texto del mail
    OP-XXXX control.md            controles de fidelidad y avisos (interno, en español)
Con --solo-anexo genera solo el Anexo, como borrador para revisar la traducción.

Códigos de salida: 0 ok · 2 datos inválidos o palabras sin traducción (no se genera nada).
"""
import argparse
import html
import json
import os
import re
import sys
import tempfile
from collections import OrderedDict
from datetime import date, datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..")
ASSETS = os.path.join(RAIZ, "assets")

# Texto fijo de la página 1: (inglés, chino simplificado). No se cambia por pedido.
REMARKS_INTRO = (
    "Please read this page before quoting. General rules apply to all products. Specific rules apply to this request. "
    "If they differ, the specific rule applies.",
    "报价前请阅读本页。通用规则适用于所有产品。特定规则仅适用于本次询价。如两者不一致，以特定规则为准。",
)
GENERAL_RULES = [
    ("If you do not have the exact size or specification, quote the closest reasonable option. Very different products will not be approved.",
     "如果没有完全相同的尺寸或规格，请报价最接近的合理选项。差别很大的产品将不会被批准。"),
    ("Mark every difference from our request as a DEVIATION and explain it.",
     "凡与我们要求不同之处，请标明为“偏差”（DEVIATION）并加以说明。"),
    ("Use our type marks, one line per item. State whether the price is per unit or per m².",
     "请使用我们的型号编号，每个项目一行。请注明价格是按件还是按平方米计算。"),
    ("If you cannot quote an item, keep the line and write NOT AVAILABLE.",
     "如果某个项目无法报价，请保留该行并填写“NOT AVAILABLE”（无法提供）。"),
    ("Quote in USD and state Incoterm, port and lead time.",
     "请以美元报价，并注明贸易术语（Incoterm）、港口和交货期。"),
    ("Destination: Buenos Aires, Argentina. We have our own freight forwarder.",
     "目的地：阿根廷布宜诺斯艾利斯。我们有自己的货运代理。"),
    ("State the total volume of the order in cubic metres (CBM). This is mandatory.",
     "请注明订单的总体积（立方米，CBM）。此项为必填。"),
    ("If anything is unclear, ask us before quoting.",
     "如有任何不清楚之处，请在报价前先询问我们。"),
]
ZH = {"rfq": "询价单", "ref": "编号", "date": "日期", "reply": "回复截止日期", "remarks": "备注",
      "general": "通用规则", "specific": "特定规则", "annex": "附件", "sector": "产品类别"}
ORD = {1: "st", 2: "nd", 3: "rd"}


def e(x):
    return html.escape(str(x)) if x not in (None, "") else ""


def fecha_txt(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%d.%m.%Y")
    except Exception:  # noqa: BLE001
        return s or ""


def numeros(s):
    return re.findall(r"\d+(?:[.,]\d+)?", str(s))


def num(s):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(s or ""))
    if not m:
        return None
    x = m.group(0)
    if "," in x and "." not in x:
        x = x.replace(",", ".")
    return float(x)


def ordinal(n):
    return f"{n}{'th' if n % 100 in (11, 12, 13) else ORD.get(n % 10, 'th')}"


# ---------------------------------------------------------------- traducción fiel
class Traductor:
    """Traduce solo con el glosario. Lo que no conoce no lo inventa: lo anota en self.desconocidas."""

    def __init__(self, extra=None):
        with open(os.path.join(RAIZ, "references", "glosario.json"), encoding="utf-8") as f:
            g = json.load(f)
        self.celdas = dict(g["celdas"])
        self.reglas = g["reglas"]
        self.frases = dict(g["frases"])
        for k, v in (extra or {}).items():
            self.celdas[k] = v
            self.frases[k] = v
        self.abrev = g.get("abreviaturas_en", {})
        claves = sorted(self.frases, key=len, reverse=True)
        self.re_frases = re.compile(r"(?<![\wÁÉÍÓÚÑáéíóúñ])(" + "|".join(re.escape(k) for k in claves) + r")(?![\wÁÉÍÓÚÑáéíóúñ])")
        ok = set()
        for v in list(self.celdas.values()) + list(self.frases.values()) + ["floor st nd rd th Grand total"]:
            ok.update(w.lower() for w in re.findall(r"[A-Za-z]+", v))
        self.ok = ok | {"mm", "cm", "m", "x", "ml", "kg"}
        self.desconocidas = OrderedDict()
        self.usadas = set()

    def __call__(self, texto, donde=""):
        t = str(texto).strip() if texto is not None else ""
        if not t:
            return ""
        if t in self.celdas:
            out = self.celdas[t]
        else:
            out = t
            for patron, reemplazo in self.reglas:
                if reemplazo == "FLOOR_ORDINAL":
                    out = re.sub(patron, lambda m: f"{ordinal(int(m.group(1)))} floor", out)
                else:
                    out = re.sub(patron, reemplazo, out)
            out = self.re_frases.sub(lambda m: self.frases[m.group(1)], out)
        for w in re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]+", out):
            if w in ("FFL", "IGU"):
                self.usadas.add(w)
            if w.lower() in self.ok or (w.isupper() and len(w) <= 3):
                continue
            self.desconocidas.setdefault(w, donde or t)
        if numeros(t) != numeros(out):
            self.desconocidas.setdefault(f"(números alterados en '{t}')", donde)
        return out


# ---------------------------------------------------------------- planillas
def preparar_planillas(d, tr):
    """Traduce las planillas y controla fidelidad. Devuelve (planillas, controles, errores)."""
    salida, ctl, err = [], [], []
    for p in (d.get("anexo") or {}).get("planillas", []):
        cols_o = p["columnas"]
        cols = [tr(c, f"encabezado de {p['titulo']}") for c in cols_o]
        iq = next((k for k, c in enumerate(cols) if c == "Qty"), None)
        ia = next((k for k, c in enumerate(cols) if c == "Area"), None)
        filas, bq, ba, tq_, ta_, n = [], 0, 0.0, 0, 0.0, 0
        for f in p["filas"]:
            if isinstance(f, dict) and "subtotal" in f:
                sub = f["subtotal"]
                sq = num(sub[iq]) if iq is not None and len(sub) > iq else None
                sa = num(sub[ia]) if ia is not None and len(sub) > ia else None
                if sq is not None and abs(sq - bq) > 1e-9:
                    err.append(f"{p['titulo']}: un subtotal de cantidad dice {sq:g} y sus filas suman {bq:g}.")
                if sa is not None and abs(sa - ba) > 0.03:
                    err.append(f"{p['titulo']}: un subtotal de área dice {sa:.2f} y sus filas suman {ba:.2f}.")
                filas.append({"subtotal": [tr(c, p["titulo"]) for c in sub]})
                bq, ba = 0, 0.0
                continue
            if len(f) != len(cols_o):
                err.append(f"{p['titulo']}: una fila tiene {len(f)} celdas y la planilla {len(cols_o)} columnas: {f}")
                continue
            q = (num(f[iq]) or 0) if iq is not None else 0
            a = (num(f[ia]) or 0) if ia is not None else 0
            bq, tq_, ba, ta_, n = bq + q, tq_ + q, ba + a, ta_ + a, n + 1
            filas.append([tr(c, f"{p['titulo']} · {f[0]}") for c in f])
        total = None
        if p.get("total"):
            total = [tr(c, p["titulo"]) for c in p["total"]]
            tq = num(p["total"][iq]) if iq is not None and len(p["total"]) > iq else None
            if tq is not None and abs(tq - tq_) > 1e-9:
                err.append(f"{p['titulo']}: el total general dice {tq:g} y las filas suman {tq_:g}.")
            ta = num(p["total"][ia]) if ia is not None and len(p["total"]) > ia else None
            if ta is not None and abs(ta - ta_) > 0.1:
                err.append(f"{p['titulo']}: el área total dice {ta:.2f} y las filas suman {ta_:.2f}.")
        ctl.append(f"{p['titulo']}: {n} filas · {tq_:g} unidades" + (f" · {ta_:.2f} m²" if ia is not None else "")
                   + " · subtotales y total cierran.")
        salida.append({"titulo_o": p["titulo"], "titulo": tr(p["titulo"], "título"), "cols": cols,
                       "filas": filas, "total": total, "iq": iq, "ia": ia, "n": n, "q": tq_, "a": ta_,
                       "nota": p.get("nota")})
    return salida, ctl, err


# ---------------------------------------------------------------- HTML
CSS = """
@font-face{font-family:Archivo;src:url('{F}/Archivo-SemiExpanded-SemiBold.ttf');font-weight:600}
@font-face{font-family:Inter;src:url('{F}/Inter-Regular.ttf');font-weight:400}
@font-face{font-family:Inter;src:url('{F}/Inter-SemiBold.ttf');font-weight:600}
@font-face{font-family:Inter;src:url('{F}/Inter-Bold.ttf');font-weight:700}
@font-face{font-family:'IBM Plex Mono';src:url('{F}/IBMPlexMono-Regular.ttf');font-weight:400}
@font-face{font-family:'IBM Plex Mono';src:url('{F}/IBMPlexMono-Medium.ttf');font-weight:500}
@font-face{font-family:ZH;src:url('{F}/WenQuanYiZenHei-SC.ttf')}
@page{size:A4;margin:14mm 14mm 20mm}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact}
body{font-family:Inter,ZH,Arial,sans-serif;color:#1C1C1C;font-size:10px}
.brk{page-break-before:always}
tr{page-break-inside:avoid}
thead{display:table-header-group}
.top{background:#1C1C1C;color:#FAFAF5;padding:8mm 9mm 7mm;position:relative}
.top::after{content:"";position:absolute;left:9mm;bottom:0;width:120px;height:3px;background:#D16B21}
.top img{height:15px}
.mono{font-family:'IBM Plex Mono',Consolas,monospace;letter-spacing:1px}
.top .k{font-size:8px;color:#ADADA8;margin-top:11px}
.top h1{font-family:Archivo,Arial,sans-serif;font-size:24px;font-weight:600;letter-spacing:-.5px;margin-top:4px}
.top .meta{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:13px}
.top .meta .l{font-size:7.5px;color:#ADADA8}.top .meta .v{font-size:11px;margin-top:3px}
.top .meta .v.or{color:#E8843C;font-weight:600}
h2{font-family:Archivo,Arial,sans-serif;font-size:16px;font-weight:600;margin:16px 0 8px;letter-spacing:-.3px}
h2 .n{font-family:'IBM Plex Mono',monospace;font-size:9px;color:#D16B21;margin-right:8px;letter-spacing:1px}
h3{font-family:Archivo,Arial,sans-serif;font-size:12px;font-weight:600;margin:14px 0 4px}
h3 .o{font-family:'IBM Plex Mono',monospace;font-size:7.5px;color:#66655F;font-weight:400;letter-spacing:.5px;margin-left:8px}
p{line-height:1.5}
.sub{font-size:9px;color:#66655F;margin-bottom:4px}
table{width:100%;border-collapse:collapse;margin-top:4px}
th{font-family:'IBM Plex Mono',monospace;font-size:7px;font-weight:500;letter-spacing:.6px;color:#66655F;text-align:left;padding:0 4px 5px;border-bottom:2px solid #1C1C1C;vertical-align:bottom}
td{font-size:8.4px;padding:2.6px 4px;border-bottom:1px solid #DCDAD1;vertical-align:top;line-height:1.35}
td.c{font-family:'IBM Plex Mono',monospace;font-weight:500;white-space:nowrap}
.r{text-align:right;white-space:nowrap}
tr.st td{background:#F1F0E8;font-weight:600;border-bottom:1px solid #ADADA8}
tr.tt td{background:#1C1C1C;color:#FAFAF5;font-weight:600}
td .s{color:#66655F;font-size:8.5px;margin-top:2px}
.see{font-family:'IBM Plex Mono',monospace;font-size:8px;color:#D16B21;font-weight:500;white-space:nowrap}
.cond{display:grid;grid-template-columns:repeat(3,1fr);gap:0 18px;border-top:2px solid #1C1C1C}
.cond>div{padding:7px 0;border-bottom:1px solid #DCDAD1}
.cond .l{font-family:'IBM Plex Mono',monospace;font-size:7px;letter-spacing:.8px;color:#66655F}
.cond .v{font-size:9.5px;margin-top:2px}
.rule{border:1px solid #D16B21;margin-top:6px}
.rule .h{font-family:'IBM Plex Mono',monospace;background:#D16B21;color:#fff;font-size:8px;font-weight:500;letter-spacing:1px;padding:5px 12px}
.rule .b{padding:10px 12px;font-size:10.5px;line-height:1.55}
.rule .zh{color:#3A3936;font-size:10px;margin-top:6px;border-top:1px solid #DCDAD1;padding-top:6px}
.tag{font-family:'IBM Plex Mono',monospace;font-size:7px;letter-spacing:.8px;padding:2px 5px;display:inline-block;white-space:nowrap}
.tag.fijo{background:#1C1C1C;color:#FAFAF5}.tag.flex{border:1px solid #66655F;color:#3A3936}
td.no{color:#9A3D0C}
ol,ul{padding-left:16px}li{line-height:1.5;margin:3px 0;font-size:9.5px}
.box{background:#F1F0E8;padding:9px 12px;margin-top:8px;font-size:9.5px;line-height:1.5}
.annex-h{border-bottom:3px solid #D16B21;padding-bottom:6px;display:flex;justify-content:space-between;align-items:flex-end}
.annex-h .t{font-family:Archivo,Arial,sans-serif;font-size:22px;font-weight:600}
.annex-h img{height:13px}
.hd{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid #D16B21;padding-bottom:6px;margin-bottom:4px}
.hd .t{font-family:Archivo,Arial,sans-serif;font-size:20px;font-weight:600;letter-spacing:-.4px}
.hd .k{font-family:'IBM Plex Mono',monospace;font-size:8px;color:#66655F;letter-spacing:1px}
.hd img{height:13px}
.p1{display:flex;flex-direction:column;height:262mm;page-break-after:always}
.p1 .lg{display:flex;justify-content:space-between;align-items:center}
.p1 .lg img{height:14px}.p1 .lg span{font-family:'IBM Plex Mono',monospace;font-size:7.5px;color:#66655F;letter-spacing:1px}
.p1 h1{font-family:Archivo,Arial,sans-serif;font-size:27px;font-weight:600;letter-spacing:-.6px;line-height:1.1;margin-top:16px}
.p1 .rb{font-size:13px;margin-top:5px;color:#3A3936}.p1 .rb .z{color:#66655F;font-size:11px;margin-left:8px}
.p1 .bar{width:120px;height:3px;background:#D16B21;margin-top:12px}
.p1 .meta{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;border-top:2px solid #1C1C1C;border-bottom:1px solid #DCDAD1;margin-top:12px;padding:8px 0}
.p1 .meta .l{font-family:'IBM Plex Mono',monospace;font-size:7px;letter-spacing:.8px;color:#66655F}
.p1 .meta .v{font-size:11px;margin-top:3px;font-weight:600}.p1 .meta .v.or{color:#A9520F}
.p1 h2{margin:18px 0 6px}
.zh{font-family:ZH,sans-serif;color:#66655F;font-size:9.5px;line-height:1.5;margin-top:2px}
.intro{background:#F1F0E8;padding:9px 12px;font-size:10px;line-height:1.5}
.lbl{font-family:'IBM Plex Mono',monospace;font-size:8px;font-weight:500;letter-spacing:1px;color:#D16B21;margin:14px 0 4px}
.lbl .z{color:#66655F;margin-left:6px;letter-spacing:0}
.gr{border-top:2px solid #1C1C1C}
.gr div.r1{display:flex;gap:10px;padding:6px 0;border-bottom:1px solid #DCDAD1}
.gr .n{font-family:'IBM Plex Mono',monospace;font-size:9px;color:#D16B21;font-weight:500;width:14px;padding-top:1px}
.gr .t{font-size:10px;line-height:1.45}
.sp{flex:1;border:1.5px solid #1C1C1C;margin-top:2px;min-height:40mm}
.an-note{font-size:8.5px;color:#66655F;margin:-2px 0 6px}
"""


def _cls(p, k, base=""):
    if k in (p["iq"], p["ia"]) or p["cols"][k] in ("Width", "Height"):
        return "r"
    return base


def html_planillas(pls, tr):
    out = []
    abrev = " · ".join(f"{k}: {v}" for k, v in tr.abrev.items() if k in tr.usadas)
    aviso = ("Faithful translation of the client's schedules: type marks, sizes, quantities, models and descriptions are as in the original."
             + (f" Abbreviations: {abrev}." if abrev else ""))
    for k_, p in enumerate(pls):
        ths = "".join(f'<th class="{_cls(p, k)}">{e(c).upper()}</th>' for k, c in enumerate(p["cols"]))
        cuerpo = []
        for f in p["filas"]:
            if isinstance(f, dict):
                cuerpo.append('<tr class="st">' + "".join(f'<td class="{_cls(p, k)}">{e(c)}</td>' for k, c in enumerate(f["subtotal"])) + "</tr>")
            else:
                cuerpo.append("<tr>" + "".join(f'<td class="{_cls(p, k, "c" if k == 0 else "")}">{e(c)}</td>' for k, c in enumerate(f)) + "</tr>")
        if p["total"]:
            cuerpo.append('<tr class="tt">' + "".join(f'<td class="{_cls(p, k)}">{e(c)}</td>' for k, c in enumerate(p["total"])) + "</tr>")
        nota = (f'<p class="an-note">{e(aviso)}</p>' if k_ == 0 else "") + (f'<p class="sub">{e(p["nota"])}</p>' if p.get("nota") else "")
        out.append(f'{"<div class=brk></div>" if k_ else ""}<h3>ANNEX {p["ref"]} · {e(p["titulo"])}<span class="o">{ZH["annex"]} · ORIGINAL: {e(p["titulo_o"])}</span></h3>{nota}'
                   f'<table><thead><tr>{ths}</tr></thead><tbody>{"".join(cuerpo)}</tbody></table>')
    return "".join(out)


def html_pagina1(d):
    """Página 1: el template fijo. Solo cambian proyecto, ciudad, rubro, referencia y fechas."""
    logo = "file://" + os.path.abspath(os.path.join(ASSETS, "logo", "logo-positivo-carbon.svg"))
    hoy = d.get("fecha") or date.today().isoformat()
    resp = d.get("responder_antes") or (datetime.strptime(hoy, "%Y-%m-%d") + timedelta(days=7)).date().isoformat()
    titulo = f"{d['proyecto'].strip().upper()} · {d['ciudad'].strip().upper()}"
    rubro_zh = f'<span class="z">{e(d["rubro_zh"])}</span>' if d.get("rubro_zh") else ""
    reglas = "".join(f'<div class="r1"><div class="n">{i}</div><div class="t">{e(en)}<div class="zh">{e(zh)}</div></div></div>'
                     for i, (en, zh) in enumerate(GENERAL_RULES, 1))
    return f"""<div class="p1">
 <div class="lg"><img src="{logo}"><span>REQUEST FOR QUOTATION · {ZH["rfq"]}</span></div>
 <h1>{e(titulo)}</h1>
 <div class="rb">{e(d["rubro"])}{rubro_zh}</div>
 <div class="bar"></div>
 <div class="meta">
  <div><div class="l">DOCUMENT · 文件</div><div class="v">Request for quotation</div></div>
  <div><div class="l">REFERENCE · {ZH["ref"]}</div><div class="v">{e(d["op"])}</div></div>
  <div><div class="l">DATE · {ZH["date"]}</div><div class="v">{fecha_txt(hoy)}</div></div>
  <div><div class="l">REPLY BEFORE · {ZH["reply"]}</div><div class="v or">{fecha_txt(resp)}</div></div>
 </div>
 <h2>Remarks <span style="font-size:12px;color:#66655F;font-weight:400">· {ZH["remarks"]}</span></h2>
 <div class="intro">{e(REMARKS_INTRO[0])}<div class="zh">{e(REMARKS_INTRO[1])}</div></div>
 <div class="lbl">GENERAL RULES<span class="z">{ZH["general"]}</span></div>
 <div class="gr">{reglas}</div>
 <div class="lbl">SPECIFIC RULES · THIS REQUEST<span class="z">{ZH["specific"]}</span></div>
 <div class="sp"></div>
</div>"""


def documento(cuerpo, css=None):
    F = "file://" + os.path.abspath(os.path.join(ASSETS, "fuentes"))
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{(css or CSS).replace("{F}", F)}</style></head><body>{cuerpo}</body></html>'


def pdf(html_txt, ruta_pdf):
    from playwright.sync_api import sync_playwright
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as t:
        t.write(html_txt)
        ruta_html = t.name
    with sync_playwright() as p:
        b = None
        for kw in [{}, {"channel": "chrome"}] + [{"executable_path": x} for x in (
                os.environ.get("TB_CHROME"), "/usr/bin/google-chrome", "/opt/pw-browsers/chromium/chrome-linux64/chrome",
                "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome") if x and os.path.exists(x)]:
            try:
                b = p.chromium.launch(**kw)
                break
            except Exception:  # noqa: BLE001
                continue
        if b is None:
            raise RuntimeError("No se pudo abrir Chrome/Chromium para generar el PDF.")
        pg = b.new_page()
        pg.goto("file://" + ruta_html)
        pg.evaluate("document.fonts.ready")
        pg.pdf(path=ruta_pdf, prefer_css_page_size=True, print_background=True)
        b.close()


# ---------------------------------------------------------------- planos traducidos (PyMuPDF)
def traducir_lamina(ruta, pagina, tr, ocultar):
    """Copia la página del original y reemplaza cada texto por su traducción, en el mismo lugar.
    Los dibujos (líneas, imágenes) no se tocan. Devuelve un documento de una página."""
    import pymupdf
    src = pymupdf.open(ruta)
    doc = pymupdf.open()
    doc.insert_pdf(src, from_page=pagina - 1, to_page=pagina - 1)
    pg = doc[0]
    cambios = []
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for sp in ln["spans"]:
                t = sp["text"].strip()
                if not t:
                    continue
                oculto = any(o.lower() in t.lower() for o in ocultar)
                nuevo = "" if oculto else tr(t, f"plano, página {pagina}")
                if nuevo != t:
                    r = pymupdf.Rect(sp["bbox"])
                    pg.add_redact_annot(r, fill=(1, 1, 1))
                    cambios.append((sp["origin"], sp["size"], nuevo, r))
    pg.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    for (x, y), size, nuevo, r in cambios:
        if not nuevo:
            continue
        fs = size
        ancho = pymupdf.get_text_length(nuevo, "helv", fs)
        lim = pg.rect.width - x - 4
        if ancho > lim:
            fs = fs * lim / ancho
        pg.insert_text((x, y), nuevo, fontsize=fs, fontname="helv", color=(0, 0, 0))
    return doc, len(cambios)


def pagina_lamina(salida, doc1, ref, titulo, titulo_o):
    """Agrega a 'salida' una hoja A4 apaisada con encabezado de marca y el plano traducido (vectorial)."""
    import pymupdf
    F = os.path.join(ASSETS, "fuentes")
    W, H = 842, 595
    pg = salida.new_page(width=W, height=H)
    pg.insert_text((40, 40), f"ANNEX {ref}", fontsize=7.5, fontfile=os.path.join(F, "IBMPlexMono-Medium.ttf"), fontname="plexm", color=(0.82, 0.42, 0.13))
    pg.insert_text((40 + pymupdf.get_text_length(f"ANNEX {ref}", "cour", 7.5) + 6, 40), "附件", fontsize=7.5, fontfile=os.path.join(F, "WenQuanYiZenHei-SC.ttf"), fontname="zh", color=(0.4, 0.4, 0.37))
    pg.insert_text((40, 60), titulo, fontsize=15, fontfile=os.path.join(F, "Archivo-SemiExpanded-SemiBold.ttf"), fontname="arch", color=(0.11, 0.11, 0.11))
    nota = f"TRANSLATED FROM THE CLIENT'S DRAWING · ORIGINAL TITLE: {titulo_o}"
    pg.insert_text((W - 40 - pymupdf.get_text_length(nota, "cour", 6.5), 60), nota, fontsize=6.5, fontfile=os.path.join(F, "IBMPlexMono-Regular.ttf"), fontname="plex", color=(0.4, 0.4, 0.37))
    pg.draw_line((40, 68), (W - 40, 68), color=(0.82, 0.42, 0.13), width=1.5)
    caja = pymupdf.Rect(40, 78, W - 40, H - 46)
    pg.draw_rect(caja, color=(0.86, 0.85, 0.82), width=0.6)
    pg.show_pdf_page(caja + (6, 6, -6, -6), doc1, 0, keep_proportion=True)


def ensamblar(partes, ruta, pie, sin_pie=frozenset()):
    """Une las partes (rutas PDF o documentos PyMuPDF) y estampa el pie con número de página."""
    import pymupdf
    F = os.path.join(ASSETS, "fuentes")
    out = pymupdf.open()
    for x in partes:
        d = pymupdf.open(x) if isinstance(x, str) else x
        out.insert_pdf(d)
    n = len(out)
    for i, pg in enumerate(out):
        if i in sin_pie:
            continue
        W, H = pg.rect.width, pg.rect.height
        y = H - 26
        pg.draw_line((40, y - 9), (W - 40, y - 9), color=(0.86, 0.85, 0.82), width=0.5)
        kw = dict(fontsize=6.5, fontfile=os.path.join(F, "IBMPlexMono-Regular.ttf"), fontname="plex", color=(0.4, 0.4, 0.37))
        pg.insert_text((40, y), pie, **kw)
        txt = f"PAGE {i + 1} / {n}"
        pg.insert_text((W - 40 - pymupdf.get_text_length(txt, "cour", 6.5), y), txt, **kw)
    out.subset_fonts()
    out.save(ruta, garbage=3, deflate=True)


def mail(d, resp):
    prov = (d.get("proveedor") or {}).get("contacto") or "Sir/Madam"
    return f"""Subject: RFQ {d['op']} · {d['proyecto'].upper()} · {d['ciudad'].upper()} · {d['rubro']} · TECNO.BUILD

Dear {prov},

Please find attached our request for quotation {d['op']}:
- {d['op']} RFQ.pdf: page 1 (remarks) + annex (drawings and schedules)

Please read page 1 before quoting, and reply before {fecha_txt(resp)}.

Best regards,
TECNO.BUILD
"""


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("--salida", default=None)
    ap.add_argument("--solo-anexo", action="store_true", help="genera solo el anexo (borrador para revisar la traducción)")
    a = ap.parse_args()
    try:
        with open(a.json, encoding="utf-8") as f:
            d = json.load(f)
    except Exception as ex:  # noqa: BLE001
        print(f"ERROR: no pude leer el JSON: {ex}")
        sys.exit(2)
    cu = d.get("cuestionario") or {}
    sin = [k for k in ("rubro", "incluye", "proyecto", "ciudad", "op", "responder_antes") if not str(cu.get(k) or "").strip()]
    if sin:
        print("ERROR: falta el cuestionario del usuario (references/cuestionario.md). Sin respuesta para: " + ", ".join(sin)
              + ". Preguntá antes de armar: no se asume el rubro ni qué partes del material se cotizan.")
        sys.exit(2)
    falta = [k for k in ("op", "proyecto", "ciudad", "rubro") if not str(d.get(k) or "").strip()]
    if falta:
        print("ERROR: faltan datos para la página 1: " + ", ".join(falta) + " (op = OP-XXXX, proyecto, ciudad, rubro en inglés).")
        sys.exit(2)

    tr = Traductor(d.get("glosario_extra"))
    pls, ctl, err = preparar_planillas(d, tr)
    tmp = tempfile.mkdtemp()
    base = os.path.dirname(os.path.abspath(a.json))
    ocultar = (d.get("anexo") or {}).get("ocultar", [])
    lams = []
    for l in (d.get("anexo") or {}).get("laminas", []):
        ruta = l["pdf"] if os.path.isabs(l["pdf"]) else os.path.join(base, l["pdf"])
        doc1, ncamb = traducir_lamina(ruta, l["pagina"], tr, ocultar)
        lams.append({"doc": doc1, "titulo_o": l["titulo"], "titulo": tr(l["titulo"], "título de plano"), "n": ncamb})
        ctl.append(f"Plano {l['titulo']} (p. {l['pagina']}): {ncamb} textos traducidos en el mismo lugar; el dibujo no se toca.")
    for j, p in enumerate(pls, len(lams) + 1):
        p["ref"] = f"A.{j}"
    if tr.desconocidas:
        err.append("Palabras sin traducción en el glosario (no se inventan; agregalas a glosario_extra con el OK del usuario):\n  "
                   + "\n  ".join(f"'{w}'  ← en: {donde}" for w, donde in tr.desconocidas.items()))
    if err:
        print("ERRORES (no se generó nada):\n- " + "\n- ".join(err))
        sys.exit(2)

    av = []
    for k in ("cliente", "contacto_cliente", "direccion"):
        if d.get(k):
            av.append(f"'{k}' no se incluye: al proveedor solo llegan el nombre del proyecto y la ciudad.")
    if lams:
        av.append("Planos: revisá que el dibujo no muestre datos del cliente (logos, carteles, contactos). Los textos se pueden tapar con anexo.ocultar.")
    av.append("El recuadro Specific rules de la página 1 queda en blanco: lo completa TECNO.BUILD.")

    out = a.salida or ("/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.getcwd())
    os.makedirs(out, exist_ok=True)
    op = d["op"]
    pie = f"TECNO.BUILD · REF {op}"
    archivos = []
    import pymupdf
    partes = []
    if not a.solo_anexo:
        r1 = os.path.join(tmp, "pagina1.pdf")
        pdf(documento(html_pagina1(d)), r1)
        partes.append(r1)
    if lams:
        planos = pymupdf.open()
        for i, l in enumerate(lams, 1):
            pagina_lamina(planos, l["doc"], f"A.{i}", l["titulo"].capitalize(), l["titulo_o"])
        partes.append(planos)
    if pls:
        r2 = os.path.join(tmp, "planillas.pdf")
        pdf(documento(html_planillas(pls, tr)), r2)
        partes.append(r2)
    ruta = os.path.join(out, f"{op} {'Annex (draft)' if a.solo_anexo else 'RFQ'}.pdf")
    ensamblar(partes, ruta, pie + " · RFQ", set())
    archivos.append(ruta)
    if not a.solo_anexo:
        hoy = d.get("fecha") or date.today().isoformat()
        resp = d.get("responder_antes") or (datetime.strptime(hoy, "%Y-%m-%d") + timedelta(days=7)).date().isoformat()
        r = os.path.join(out, f"{op} email.txt")
        with open(r, "w", encoding="utf-8") as f:
            f.write(mail(d, resp))
        archivos.append(r)
    r = os.path.join(out, f"{op} control.md")
    with open(r, "w", encoding="utf-8") as f:
        f.write(f"# Control del pedido {op}\n\n## Cuestionario (respuestas del usuario)\n"
                + "\n".join(f"- **{k}**: {v}" for k, v in cu.items()) + "\n\n## Fidelidad del anexo\n" + "\n".join(f"- {x}" for x in ctl)
                + "\n- Cada número de cada celda es idéntico al original (controlado celda por celda).\n\n## Avisos\n"
                + ("\n".join(f"- {x}" for x in av) if av else "Sin avisos.") + "\n")
    archivos.append(r)
    print("OK")
    print("\n".join(archivos))
    print("\nFIDELIDAD:\n- " + "\n- ".join(ctl))
    if av:
        print("\nAVISOS:\n- " + "\n- ".join(av))


if __name__ == "__main__":
    main()
