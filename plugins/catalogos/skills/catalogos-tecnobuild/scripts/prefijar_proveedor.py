#!/usr/bin/env python3
"""Pone las iniciales del proveedor en los códigos TB: TB-PA02-050 -> TB-TK-PA02-050.

Se llama solo desde armar_excel.py (es idempotente: si el código ya trae las iniciales, no lo toca).
Las iniciales salen de datos/proveedores.json  {"TAKA": "TK", "GRAND": "GR", "HNOSS": "HN"}.
Para un proveedor nuevo, agregarlo ahí (2 letras, mayúsculas, únicas).
"""
import json
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
PROVEEDORES = os.path.join(os.path.dirname(AQUI), "datos", "proveedores.json")


def iniciales(clave):
    return json.load(open(PROVEEDORES, encoding="utf-8"))[clave]


def prefijar(carpeta):
    datos = os.path.join(carpeta, "datos")
    ini = iniciales(json.load(open(os.path.join(datos, "familias-tb.json"), encoding="utf-8"))["proveedor"]["clave"])
    patron = re.compile(r"TB-(?!(?:TK|GR|HN)-)")
    for nombre in ("familias-tb.json", "transcripcion.json"):
        ruta = os.path.join(datos, nombre)
        if os.path.exists(ruta):
            t = open(ruta, encoding="utf-8").read()
            n = patron.sub(f"TB-{ini}-", t)
            if n != t:
                open(ruta, "w", encoding="utf-8").write(n)
