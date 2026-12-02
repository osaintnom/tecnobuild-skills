"""Entrega la plantilla vacía del Excel modelo TECNO.BUILD (v2.1).

Uso: python3 plantilla.py [--salida CARPETA]

Copia assets/plantilla/TECNOBUILD-cotizacion-plantilla-v2.1.xlsx a la carpeta de salida.
Si el archivo no está o no se puede abrir, la crea de cero con plantilla_excel.py (mismo formato).
"""
import argparse
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
NOMBRE = "TECNOBUILD-cotizacion-plantilla-v2.1.xlsx"
ORIGEN = os.path.normpath(os.path.join(AQUI, "..", "assets", "plantilla", NOMBRE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida")
    a = ap.parse_args()
    out = a.salida or ("/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.getcwd())
    os.makedirs(out, exist_ok=True)
    destino = os.path.join(out, NOMBRE)
    try:
        import openpyxl
        openpyxl.load_workbook(ORIGEN)  # valida que abra
        shutil.copyfile(ORIGEN, destino)
        print("Plantilla copiada:", destino)
    except Exception as e:  # noqa: BLE001
        import plantilla_excel
        plantilla_excel.construir({"cot": {}, "opciones": [{"nombre": None, "material": None}], "incluye": [], "items": []}).save(destino)
        print(f"Plantilla creada de cero ({e.__class__.__name__}):", destino)


if __name__ == "__main__":
    main()
