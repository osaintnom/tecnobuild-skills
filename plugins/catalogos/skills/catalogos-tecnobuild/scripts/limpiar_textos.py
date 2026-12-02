#!/usr/bin/env python3
"""Tapa en blanco los textos que quedaron dentro de las fotos recortadas (códigos, marca, material).

Uso (desde PROCESAMIENTO):
    python3 scripts/limpiar_textos.py CARPETA [CARPETA...]

Corre el OCR de macOS sobre cada foto de imagenes/04-modelos (ampliada x2 para leer letra chica)
y tapa el texto que está sobre fondo blanco (rótulos). Lo que el OCR lee sobre el metal son reflejos y queda.
Al final vuelve a leer y lista las fotos donde todavía se lee algo del proveedor.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
OCR = os.path.join(AQUI, "mac", "ocr.js")
TAPAR = re.compile(r"[A-Za-z一-鿿]|\d{3,}")
PROVEEDOR = re.compile(r"\b(TK|TVA|TAKA|GRAND|HNOSS|HNS)\b|TK-|TVA-", re.I)


def ocr(rutas):
    out = {}
    for i in range(0, len(rutas), 60):
        r = subprocess.run(["osascript", "-l", "JavaScript", OCR] + rutas[i:i + 60], capture_output=True, text=True)
        out.update(json.loads(r.stdout or "{}"))
    return out


def main():
    for carpeta in sys.argv[1:]:
        d = os.path.join(carpeta, "imagenes", "04-modelos")
        if not os.path.isdir(d):
            continue
        tmp = tempfile.mkdtemp()
        fotos = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
        grandes = []
        for f in fotos:
            im = Image.open(os.path.join(d, f)).convert("RGB")
            im.resize((im.width * 2, im.height * 2)).save(os.path.join(tmp, f), quality=95)
            grandes.append(os.path.join(tmp, f))
        n = 0
        for ruta, items in ocr(grandes).items():
            f = os.path.basename(ruta)
            im = Image.open(os.path.join(d, f)).convert("RGB")
            dib = ImageDraw.Draw(im)
            cambio = False
            for t, x, y, w, h in items:
                caja = [max(0, x / 2), max(0, y / 2), min(im.width, (x + w) / 2), min(im.height, (y + h) / 2)]
                fondo = np.asarray(im.convert("L").crop(tuple(int(v) for v in caja))).astype(float)
                sobre_blanco = fondo.size and (fondo > 225).mean() > 0.55
                # un rótulo real está sobre fondo blanco; lo que el OCR "lee" sobre el metal son reflejos
                if PROVEEDOR.search(t) or (TAPAR.search(t) and sobre_blanco and h / 2 < im.height * 0.12):
                    dib.rectangle([x / 2 - 4, y / 2 - 4, (x + w) / 2 + 4, (y + h) / 2 + 4], fill=(255, 255, 255))
                    cambio = True
            if cambio:
                im.save(os.path.join(d, f), quality=92)
                n += 1
        quedan = [os.path.basename(r) for r, items in ocr([os.path.join(d, f) for f in fotos]).items()
                  if any(PROVEEDOR.search(t) for t, *_ in items)]
        print(f"{carpeta}: {len(fotos)} fotos · {n} con texto tapado · con rastros del proveedor: {quedan or 'ninguna'}")


if __name__ == "__main__":
    main()
