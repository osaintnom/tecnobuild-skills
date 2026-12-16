#!/usr/bin/env python3
"""Imprime el texto de un PDF página por página, respetando columnas (para extraer planillas del cliente).

Uso:
    python3 leer_pdf.py archivo.pdf [--paginas 3-7]

Usa pdftotext -layout si está instalado (mejor para tablas); si no, PyMuPDF.
Si una página no tiene texto (plano escaneado), lo avisa: hay que mirarla como imagen.
"""
import argparse
import shutil
import subprocess


def rango(txt, n):
    if not txt:
        return list(range(1, n + 1))
    a, _, b = txt.partition("-")
    return list(range(int(a), int(b or a) + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--paginas", default=None)
    a = ap.parse_args()
    import pymupdf
    doc = pymupdf.open(a.pdf)
    for p in rango(a.paginas, len(doc)):
        if shutil.which("pdftotext"):
            t = subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), a.pdf, "-"], capture_output=True, text=True).stdout
        else:
            t = doc[p - 1].get_text("text", sort=True)
        print(f"===== PÁGINA {p} =====")
        print(t if t.strip() else "(sin texto: plano o página escaneada; mirala como imagen)")


if __name__ == "__main__":
    main()
