#!/usr/bin/env python3
"""Segunda lectura del OCR, por partes y ampliada, para encontrar códigos que la primera no leyó.

Uso (desde PROCESAMIENTO):
    python3 scripts/reocr_mosaico.py CARPETA [--prefijos TK,TVA]

Corta cada página de imagenes/00-paginas en 3x2 partes con solape, las amplía x2, las pasa por OCR
y agrega a datos/ocr-paginas.json los códigos nuevos (reemplaza el texto mal leído en ese lugar).
Después hay que volver a correr recortar_modelos.py y armar_familias.py.
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from recortar_modelos import norm_codigo  # noqa: E402

OCR = os.path.join(AQUI, "mac", "ocr.js")
COLS, FILAS, ESC, SOLAPE = 3, 2, 2, 0.12


def ocr(rutas):
    out = {}
    for i in range(0, len(rutas), 40):
        r = subprocess.run(["osascript", "-l", "JavaScript", OCR] + rutas[i:i + 40], capture_output=True, text=True)
        out.update(json.loads(r.stdout or "{}"))
    return out


def se_pisan(a, b):
    return not (a[0] + a[2] < b[0] or b[0] + b[2] < a[0] or a[1] + a[3] < b[1] or b[1] + b[3] < a[1])


def main():
    carpeta = sys.argv[1].rstrip("/")
    prefijos = ["TK", "TVA"]
    if "--prefijos" in sys.argv:
        prefijos = sys.argv[sys.argv.index("--prefijos") + 1].split(",")
    ruta_json = os.path.join(carpeta, "datos", "ocr-paginas.json")
    datos = json.load(open(ruta_json, encoding="utf-8"))
    tmp = tempfile.mkdtemp()
    partes = {}
    for ruta in sorted(datos):
        im = Image.open(os.path.join(carpeta, "imagenes", "00-paginas", os.path.basename(ruta))).convert("RGB")
        W, H = im.size
        tw, th = W / COLS, H / FILAS
        for c in range(COLS):
            for f in range(FILAS):
                x0 = max(0, int(c * tw - tw * SOLAPE)); x1 = min(W, int((c + 1) * tw + tw * SOLAPE))
                y0 = max(0, int(f * th - th * SOLAPE)); y1 = min(H, int((f + 1) * th + th * SOLAPE))
                p = os.path.join(tmp, f"{os.path.basename(ruta)[:-4]}_{c}{f}.png")
                im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * ESC, (y1 - y0) * ESC)).save(p)
                partes[p] = (ruta, x0, y0)
    leidos = ocr(list(partes))
    nuevos = 0
    for p, items in leidos.items():
        ruta, x0, y0 = partes[p]
        actuales = datos[ruta]
        ya = {norm_codigo(t, prefijos) for t, *_ in actuales}
        for t, x, y, w, h in items:
            cod = norm_codigo(t, prefijos)
            if not cod or cod in ya or not any(ch.isdigit() for ch in cod):
                continue
            caja = [x0 + x / ESC, y0 + y / ESC, w / ESC, h / ESC]
            datos[ruta] = actuales = [it for it in actuales if not se_pisan(it[1:], caja)] + [[cod] + caja]
            ya.add(cod)
            nuevos += 1
            print(f"  {os.path.basename(ruta)}: {cod}  (antes: no leído)")
    json.dump(datos, open(ruta_json, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{carpeta}: {nuevos} códigos nuevos")


if __name__ == "__main__":
    main()
