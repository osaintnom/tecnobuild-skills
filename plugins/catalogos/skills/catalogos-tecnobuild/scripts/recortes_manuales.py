#!/usr/bin/env python3
"""Recortes marcados a mano, para las páginas donde el recorte automático falla
(fotos de ambiente, piezas sueltas sin recuadro).

Uso (desde PROCESAMIENTO), después de recortar_modelos.py:
    python3 scripts/recortes_manuales.py CARPETA

Lee CARPETA/datos/recortes-manuales.json:
    {"escala": 1300,                       # ancho de página con el que se midieron las coordenadas
     "modelos":  {"TK-SC10": [75, x0, y0, x1, y1], ...},   -> imagenes/04-modelos/<cod>.jpg
     "familias": {"BA08":   [35, x0, y0, x1, y1], ...}}    -> imagenes/02-fotos-principales/<clave>.jpg
Agregar "tapar" al final de un recuadro tapa en blanco los rótulos que leyó el OCR (solo sobre fondo blanco).
Los recuadros se eligen sin el rótulo del proveedor, así no hace falta tapar nada.
"""
import json
import os
import sys

from PIL import Image


def main():
    carpeta = sys.argv[1].rstrip("/")
    cfg = json.load(open(os.path.join(carpeta, "datos", "recortes-manuales.json"), encoding="utf-8"))
    esc = cfg.get("escala", 1300)
    fm = os.path.join(carpeta, "datos", "fotos-modelos.json")
    fotos = json.load(open(fm, encoding="utf-8")) if os.path.exists(fm) else {}
    paginas = {}

    ocr = {}
    ro = os.path.join(carpeta, "datos", "ocr-paginas.json")
    if os.path.exists(ro):
        for ruta, items in json.load(open(ro, encoding="utf-8")).items():
            ocr[int(os.path.basename(ruta)[1:-4])] = items

    def recortar(pag, caja):
        tapar = bool(caja and caja[-1] == "tapar")
        caja = [v for v in caja if v != "tapar"]
        if pag not in paginas:
            paginas[pag] = Image.open(os.path.join(carpeta, "imagenes", "00-paginas", f"p{pag:02d}.png")).convert("RGB")
        im = paginas[pag]
        k = im.width / esc
        x0, y0, x1, y1 = (int(v * k) for v in caja)
        rec = im.crop((x0, y0, x1, y1))
        if tapar:  # texto sobre fondo blanco (rótulos de producto): se tapa en blanco
            from PIL import ImageDraw
            d = ImageDraw.Draw(rec)
            for t, tx, ty, tw, th in ocr.get(pag, []):
                if any(ch.isalpha() for ch in t) and tx + tw > x0 and tx < x1 and ty + th > y0 and ty < y1:
                    d.rectangle([tx - x0 - 4, ty - y0 - 4, tx + tw - x0 + 4, ty + th - y0 + 4], fill=(255, 255, 255))
        return rec

    for cod, (pag, *caja) in cfg.get("modelos", {}).items():
        rel = f"imagenes/04-modelos/{cod.replace('/', '-')}.jpg"
        recortar(pag, caja).save(os.path.join(carpeta, rel), quality=92)
        nombre = fotos.get(cod, {}).get("nombre", "")
        fotos[cod] = fotos[f"{cod}@{pag}"] = {"foto": rel, "nombre": nombre, "pag": pag}
    for clave, (pag, *caja) in cfg.get("familias", {}).items():
        recortar(pag, caja).save(os.path.join(carpeta, "imagenes", "02-fotos-principales", f"{clave}.jpg"), quality=92)
    json.dump(fotos, open(fm, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{carpeta}: {len(cfg.get('modelos', {}))} modelos y {len(cfg.get('familias', {}))} fotos de familia recortados a mano")


if __name__ == "__main__":
    main()
