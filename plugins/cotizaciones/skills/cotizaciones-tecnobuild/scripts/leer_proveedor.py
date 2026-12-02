"""Lee la cotización de un proveedor (PDF o Excel) y deja todo listo para interpretarla.

Uso: python3 leer_proveedor.py ARCHIVO [--salida CARPETA]

Hace dos cosas:
1. Imprime el texto (PDF) o todas las celdas (Excel) para que lo leas.
2. Extrae las imágenes embebidas (dibujos o fotos por ítem) a CARPETA/imagenes-proveedor/,
   con nombres ordenados por página y posición: p1-01.png, p1-02.png…

No interpreta nada: la lectura y la traducción las hacés vos, siguiendo SKILL.md.
"""
import argparse
import os
import shutil
import subprocess
import sys


def salida_por_defecto():
    return "/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.getcwd()


def texto_pdf(ruta):
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", ruta, "-"], capture_output=True, text=True)
        if r.stdout.strip():
            return r.stdout
    try:
        from pypdf import PdfReader  # noqa: PLC0415

        return "\n\f".join((p.extract_text() or "") for p in PdfReader(ruta).pages)
    except ImportError:
        return "(No hay herramienta para extraer texto del PDF: leé el PDF directamente.)"


def imagenes_pdf(ruta, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hechas = []
    if shutil.which("pdfimages"):
        tmp = os.path.join(carpeta, "_tmp")
        os.makedirs(tmp, exist_ok=True)
        subprocess.run(["pdfimages", "-png", "-p", ruta, os.path.join(tmp, "img")], capture_output=True)
        por_pagina = {}
        for f in sorted(os.listdir(tmp)):
            # img-PPP-NNN.png
            partes = f.rsplit(".", 1)[0].split("-")
            if len(partes) >= 3 and partes[1].isdigit():
                por_pagina.setdefault(int(partes[1]), []).append(f)
        for pag, archivos in sorted(por_pagina.items()):
            for i, f in enumerate(archivos, start=1):
                destino = os.path.join(carpeta, f"p{pag}-{i:02d}.png")
                os.replace(os.path.join(tmp, f), destino)
                hechas.append(destino)
        shutil.rmtree(tmp, ignore_errors=True)
        return hechas
    try:
        from pypdf import PdfReader  # noqa: PLC0415

        for pag, page in enumerate(PdfReader(ruta).pages, start=1):
            for i, img in enumerate(page.images, start=1):
                ext = os.path.splitext(img.name)[1] or ".png"
                destino = os.path.join(carpeta, f"p{pag}-{i:02d}{ext}")
                with open(destino, "wb") as fh:
                    fh.write(img.data)
                hechas.append(destino)
    except ImportError:
        print("(No hay herramienta para extraer imágenes del PDF.)")
    return hechas


def celdas_excel(ruta):
    import openpyxl  # noqa: PLC0415

    wb = openpyxl.load_workbook(ruta, data_only=True)
    lineas = []
    for ws in wb.worksheets:
        lineas.append(f"=== Hoja: {ws.title} ({ws.max_row} filas × {ws.max_column} columnas) ===")
        for fila in ws.iter_rows():
            vals = [(c.coordinate, c.value) for c in fila if c.value not in (None, "")]
            if vals:
                lineas.append(" | ".join(f"{k}: {v}" for k, v in vals))
    return "\n".join(lineas), wb


def imagenes_excel(wb, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hechas = []
    for ws in wb.worksheets:
        imgs = sorted(getattr(ws, "_images", []), key=lambda im: (getattr(im.anchor, "_from", None) and im.anchor._from.row) or 0)
        for i, im in enumerate(imgs, start=1):
            fila = im.anchor._from.row + 1 if hasattr(im.anchor, "_from") else "?"
            destino = os.path.join(carpeta, f"{ws.title}-fila{fila}-{i:02d}.png")
            with open(destino, "wb") as fh:
                fh.write(im._data())
            hechas.append(destino)
    return hechas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo")
    ap.add_argument("--salida")
    a = ap.parse_args()
    out = a.salida or salida_por_defecto()
    carpeta_img = os.path.join(out, "imagenes-proveedor")
    ext = os.path.splitext(a.archivo)[1].lower()
    if ext == ".pdf":
        print(texto_pdf(a.archivo))
        imgs = imagenes_pdf(a.archivo, carpeta_img)
    elif ext in (".xlsx", ".xlsm"):
        texto, wb = celdas_excel(a.archivo)
        print(texto)
        imgs = imagenes_excel(wb, carpeta_img)
    else:
        print(f"Formato no soportado: {ext}. Se aceptan PDF y Excel (.xlsx).")
        sys.exit(2)
    print("\n=== Imágenes extraídas ===")
    print("\n".join(imgs) if imgs else "(ninguna)")


if __name__ == "__main__":
    main()
