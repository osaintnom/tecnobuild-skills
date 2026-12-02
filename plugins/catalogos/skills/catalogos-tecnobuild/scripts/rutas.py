"""Dónde está cada cosa.

- La skill (este repo): scripts, estándares (datos/rubros.json, datos/proveedores.json) y marca (assets/).
- La carpeta de trabajo "Catalogos" (en tu compu o en Drive): RAW/, PROCESAMIENTO/<PROVEEDOR-EDICION>/,
  ENTREGABLES/ y TB-modelos-MAESTRO.xlsx. No vive en el repo.

La carpeta de trabajo se busca así:
  1. variable de entorno TB_CATALOGOS, si está;
  2. la carpeta actual o alguna de arriba que tenga PROCESAMIENTO/ adentro.
"""
import os

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(SCRIPTS)
DATOS = os.path.join(SKILL, "datos")          # rubros.json, proveedores.json (estándar de la empresa)
MARCA = os.path.join(SKILL, "assets")         # marca.json, logo/, fuentes/, estilos-base.css
MAC = os.path.join(SCRIPTS, "mac")


def _buscar_catalogos():
    env = os.environ.get("TB_CATALOGOS")
    if env:
        if not os.path.isdir(os.path.join(env, "PROCESAMIENTO")):
            raise SystemExit(f"ERROR: TB_CATALOGOS={env} no tiene una carpeta PROCESAMIENTO/.")
        return os.path.abspath(env)
    d = os.getcwd()
    while True:
        if os.path.isdir(os.path.join(d, "PROCESAMIENTO")):
            return d
        if os.path.basename(d) == "PROCESAMIENTO":
            return os.path.dirname(d)
        arriba = os.path.dirname(d)
        if arriba == d:
            raise SystemExit("ERROR: no encontré la carpeta Catalogos (la que tiene PROCESAMIENTO/). "
                             "Corré el comando desde Catalogos/PROCESAMIENTO o definí TB_CATALOGOS.")
        d = arriba


def raiz():
    """Carpeta Catalogos (RAW/, PROCESAMIENTO/, ENTREGABLES/, maestro)."""
    return _buscar_catalogos()


def procesamiento():
    return os.path.join(raiz(), "PROCESAMIENTO")
