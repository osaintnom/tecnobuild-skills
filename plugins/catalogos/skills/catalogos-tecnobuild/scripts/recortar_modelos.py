#!/usr/bin/env python3
"""Recorta la foto de cada modelo a partir de las páginas del proveedor + OCR.

Uso (desde PROCESAMIENTO):
    python3 scripts/recortar_modelos.py TAKA-BARANDAS-2023 [--prefijos TK,TVA]

Necesita:
    CARPETA/imagenes/00-paginas/pNN.png      páginas del PDF (imagen original)
    CARPETA/datos/ocr-paginas.json           salida de mac/ocr.js sobre esas páginas
Escribe:
    CARPETA/imagenes/04-modelos/<codigo>.jpg  foto de cada modelo, con los textos tapados
    CARPETA/datos/fotos-modelos.json          {codigo: {"foto": ruta, "nombre": texto del catálogo, "pag": n}}

Dos tipos de rótulo:
  - barra gris (grillas de piezas): la foto es el recuadro que está arriba de la barra.
  - texto suelto (postes, herrajes): la foto es la zona alrededor del código.
Todo texto con letras dentro del recorte se tapa en blanco (códigos, marca, material).
Las cotas numéricas de los dibujos se dejan.
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

NOMBRES = [
    (r"90.?\s*flush\s*elbow", "Codo 90° al ras"), (r"90.?\s*connector", "Curva 90°"), (r"135.?\s*connector", "Curva 135°"),
    (r"180.?\s*connector", "Unión recta 180°"), (r"^t\s*connector", "Unión en T"), (r"t-type", "Pieza en T"),
    (r"adjustable\s*angle", "Codo de ángulo regulable"), (r"end\s*cap", "Tapa"), (r"end\s*scroll", "Terminal curvo"),
    (r"wall\s*flange", "Brida de pared"), (r"swivel", "Unión articulada"), (r"^\+?\s*connector", "Unión"),
    (r"welding", "Codo para soldar"), (r"top\s*bracket", "Remate superior"), (r"top\s*holder", "Soporte superior"),
    (r"handrail\s*bracket", "Soporte de pasamanos"), (r"automatic\s*lock", "Traba automática"),
    (r"bottom\s*open", "Apertura inferior"), (r"square\s*tube", "Caño cuadrado"), (r"round\s*tube", "Caño redondo"),
    (r"rectangular\s*tube", "Caño rectangular"), (r"rectangle\s*slotted", "Caño rectangular ranurado"),
    (r"double\s*slotted", "Caño doble ranura"), (r"round\s*slotted", "Caño redondo ranurado 90°"),
    (r"slot\s*elliptic", "Caño elíptico ranurado"), (r"elliptic", "Caño elíptico"), (r"u\s*channel", "Perfil U"),
    (r"glass\s*hanging\s*wheel", "Carro colgante para vidrio"), (r"clamp\s*fixing", "Soporte de caño"),
    (r"floor\s*guide", "Guía de piso"), (r"locali[sz]er", "Tope"), (r"endpiece", "Terminal de caño"),
    (r"fixed\s*fittings", "Soporte fijo"), (r"sliding\s*sleeve", "Manguito"), (r"fixed\s*glass\s*and\s*wall", "Fijación vidrio-pared"),
    (r"pivot", "Pivote"), (r"overpanel", "Conector de paño superior"), (r"stop\s*for", "Tope de paño"),
    (r"corner\s*connector", "Conector de esquina"), (r"glamping|clamping\s*connector", "Conector doble"),
    (r"roundness\s*handle", "Manija redonda"), (r"moving\s*door\s*lock", "Cerradura corrediza"), (r"pipe\s*connector", "Conector de caño"),
    (r"connecting\s*rob", "Barra de conexión"), (r"sliding\s*fixing", "Soporte de tensor"),
]
SIN_LETRAS = re.compile(r"^[\d\s.,x×*/Φφø°+\-–()=~]*$")


def traducir(t):
    s = t.strip().lower()
    for pat, es in NOMBRES:
        if re.search(pat, s):
            return es
    return ""


CONOCIDOS = set()


def norm_codigo(t, prefijos):
    if CONOCIDOS:
        for tok in re.split(r"[\s(),:]+", t.strip().upper()):
            tok = tok.replace("—", "-").replace("–", "-")
            if tok in CONOCIDOS:
                return tok
        return None
    t = t.strip().upper().replace(" ", "").replace("—", "-").replace("–", "-").replace("TK.", "TK-").replace("TK_", "TK-")
    t = t.replace("ТК", "TK").replace("Т", "T").replace("К", "K")  # cirílico del OCR
    for p in prefijos:
        m = re.match(rf"^{p}-?([A-Z0-9][A-Z0-9-]*)", t)
        if m:
            cuerpo = m.group(1)
            if p == "TK" and re.match(r"^[O0-9]{3,4}", cuerpo):
                cuerpo = re.sub(r"O", "0", cuerpo[:4]) + cuerpo[4:]
            return f"{p}-{cuerpo}"
    return None


def lum(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def es_barra(L, x, y, w, h):
    y0, y1 = int(y), int(y + h)
    x0, x1 = int(x), int(x + w)
    zona = L[max(0, y0):y1, max(0, x0 - 6):x1 + 6]
    return zona.size and np.median(zona) < 140


def extension_barra(L, x, y, w, h):
    W = L.shape[1]
    yc = int(y + h / 2)
    xl = int(x)
    while xl > 0 and L[yc, xl - 1] < 160:
        xl -= 1
    xr = int(x + w)
    # tolera los huecos claros del texto blanco de la barra (hasta 18 px), no el espacio entre recuadros
    while xr < W - 1 and (L[yc, xr + 1] < 160 or (L[yc, xr + 2:min(W, xr + 19)] < 160).any()):
        xr += 1
    xs = xl + 3
    yt = yc
    while yt > 0 and L[yt - 1, xs] < 160:
        yt -= 1
    yb = yc
    while yb < L.shape[0] - 1 and L[yb + 1, xs] < 160:
        yb += 1
    return xl, yt, xr, yb


def borde_superior(L, xl, xr, y_desde, alto_max):
    """Sube desde la barra hasta encontrar una línea horizontal (borde del recuadro)."""
    tramo = slice(xl + 4, xr - 4)
    for y in range(y_desde - 6, max(0, y_desde - alto_max), -1):
        fila = L[y, tramo]
        if fila.size and (fila < 225).mean() > 0.85:
            return y + 2
    return max(0, y_desde - alto_max)


def cargar_disposicion(carpeta):
    """datos/disposicion.json: {"izq": [páginas], "arriba": [...], "abajo": [...], "barra_abajo": [...]}"""
    ruta = os.path.join(carpeta, "datos", "disposicion.json")
    d = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
    modo = {}
    for k, pags in d.items():
        for p in pags:
            modo[p] = k
    return modo


def main():
    carpeta = sys.argv[1].rstrip("/")
    prefijos = ["TK", "TVA"]
    if "--prefijos" in sys.argv:
        prefijos = sys.argv[sys.argv.index("--prefijos") + 1].split(",")
    if "--codigos-tsv" in sys.argv:
        import csv
        for r in csv.DictReader(open(os.path.join(carpeta, "datos", "modelos.tsv"), encoding="utf-8"), delimiter="\t"):
            for c in r["codigo"].split(" / "):
                if c and not c.startswith("s/c"):
                    CONOCIDOS.add(c.strip().upper())
    ocr = json.load(open(os.path.join(carpeta, "datos", "ocr-paginas.json"), encoding="utf-8"))
    out_dir = os.path.join(carpeta, "imagenes", "04-modelos")
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    modo_pag = cargar_disposicion(carpeta)
    for ruta, items in sorted(ocr.items()):
        pag = int(re.search(r"p(\d+)\.png$", ruta).group(1))
        im = Image.open(os.path.join(carpeta, "imagenes", "00-paginas", os.path.basename(ruta))).convert("RGB")
        A = np.asarray(im).astype(float)
        L = lum(A)
        H, W = L.shape
        items = [(t, float(x), float(y), float(w), float(h)) for t, x, y, w, h in items]
        codigos = [(norm_codigo(t, prefijos), x, y, w, h) for t, x, y, w, h in items]
        codigos = [c for c in codigos if c[0]]
        cajas = []
        for cod, x, y, w, h in codigos:
            if es_barra(L, x, y, w, h):
                xl, yt, xr, yb = extension_barra(L, x, y, w, h)
                ancho = xr - xl
                if ancho < w * 1.3:
                    continue
                if modo_pag.get(pag) == "barra_abajo":
                    caja = (xl + 2, yb + 2, xr - 2, min(H, yb + int(ancho * 0.75)))
                else:
                    top = borde_superior(L, xl, xr, yt, int(ancho * 1.4))
                    caja = (xl + 2, top, xr - 2, yt - 2)
                nombre = ""
                for t, tx, ty, tw, th in items:
                    if tx >= xl - 2 and tx + tw <= xr + 2 and ty >= yt - 3 and ty + th <= yb + 3 and not norm_codigo(t, prefijos):
                        nombre = traducir(t) or nombre
            else:
                # texto suelto: la foto está a la izquierda, arriba o abajo del rótulo según la página
                modo = modo_pag.get(pag, "arriba")
                if modo == "izq":
                    mismos = [c for c in codigos if abs(c[1] - x) < W * 0.05 and c[2] < y - 5]
                    techo = max([c[2] + c[4] for c in mismos], default=H * 0.12) + 8
                    caja = (max(0, x - W * 0.075), max(techo, H * 0.10), x - W * 0.004, min(H, y + h + H * 0.075))
                elif modo == "kit":
                    caja = (max(0, x - W * 0.01), y + h + 2, min(W, x + W * 0.45), min(H, y + H * 0.42))
                elif modo == "izq_ancho":
                    caja = (max(0, x - W * 0.20), max(H * 0.08, y - H * 0.11), x - W * 0.004, min(H, y + H * 0.11))
                elif modo == "arriba_grande":
                    caja = (max(0, x - W * 0.25), max(H * 0.06, y - H * 0.80), min(W, x + W * 0.25), y - 3)
                elif modo == "abajo":
                    mismos = [c for c in codigos if abs(c[1] - x) < w and c[2] > y + 5]
                    piso = min([c[2] for c in mismos], default=H * 0.95) - 6
                    caja = (max(0, x - w * 2.5), y + h + 3, min(W, x + w * 1.6), min(piso, y + h + H * 0.25))
                else:
                    mismos = [c for c in codigos if abs((c[1] + c[3] / 2) - (x + w / 2)) < w and c[2] < y - 5]
                    techo = max([c[2] + c[4] for c in mismos], default=H * 0.10) + 6
                    caja = (max(0, x - w * 0.5), max(techo, H * 0.10, y - H * 0.30), min(W, x + w * 1.6), y - 3)
                nombre = ""
                for t, tx, ty, tw, th in items:
                    if abs(tx - x) < w and y + h < ty < y + h + 4 * h:
                        nombre = nombre or traducir(t)
            x0, y0, x1, y1 = [int(v) for v in caja]
            if x1 - x0 < 20 or y1 - y0 < 20:
                continue
            recorte = im.crop((x0, y0, x1, y1)).copy()
            d = ImageDraw.Draw(recorte)
            for t, tx, ty, tw, th in items:
                if SIN_LETRAS.match(t):
                    continue
                if tx + tw < x0 or tx > x1 or ty + th < y0 or ty > y1:
                    continue
                d.rectangle([tx - x0 - 3, ty - y0 - 3, tx - x0 + tw + 3, ty - y0 + th + 3], fill=(255, 255, 255))
            # sacar líneas de borde del recuadro original (columnas/filas oscuras en los bordes)
            g = lum(np.asarray(recorte).astype(float))
            l, r, t, b = 0, g.shape[1], 0, g.shape[0]
            for _ in range(14):
                if l < r - 10 and (g[:, l] < 200).mean() > 0.45: l += 1
                if r - 1 > l + 10 and (g[:, r - 1] < 200).mean() > 0.45: r -= 1
                if t < b - 10 and (g[t, :] < 200).mean() > 0.45: t += 1
                if b - 1 > t + 10 and (g[b - 1, :] < 200).mean() > 0.45: b -= 1
            recorte = recorte.crop((l + 1, t + 1, r - 1, b - 1))
            # si arriba quedó texto de la pieza vecina, cortar en el primer espacio en blanco
            g = lum(np.asarray(recorte).astype(float))
            blancas = (g > 238).mean(axis=1) > 0.985
            lim = int(len(blancas) * 0.30)
            corte, racha = 0, 0
            for yy in range(lim):
                racha = racha + 1 if blancas[yy] else 0
                if racha >= 5 and (g[:max(1, yy - 5)] < 120).mean() > 0.002:
                    corte = yy
            if corte:
                recorte = recorte.crop((0, corte, recorte.width, recorte.height))
            # recortar márgenes blancos
            g = lum(np.asarray(recorte).astype(float))
            filas = np.where((g < 235).sum(axis=1) > 2)[0]
            cols = np.where((g < 235).sum(axis=0) > 2)[0]
            if len(filas) and len(cols):
                recorte = recorte.crop((max(0, cols[0] - 4), max(0, filas[0] - 4), cols[-1] + 5, filas[-1] + 5))
            nom_arch = re.sub(r"[^A-Z0-9-]", "", cod) + (f"_p{pag:02d}" if cod in res else "") + ".jpg"
            recorte.save(os.path.join(out_dir, nom_arch), quality=92)
            entrada = {"foto": f"imagenes/04-modelos/{nom_arch}", "nombre": nombre, "pag": pag}
            res.setdefault(cod, entrada)
            res.setdefault(f"{cod}@{pag}", entrada)
    json.dump(res, open(os.path.join(carpeta, "datos", "fotos-modelos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("códigos con foto:", len([k for k in res if "@" not in k]))


if __name__ == "__main__":
    main()
