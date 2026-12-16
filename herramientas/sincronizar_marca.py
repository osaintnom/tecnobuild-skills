"""Copia los archivos de marca de tecnobuild-base a las skills que los necesitan.

La fuente única es plugins/tecnobuild-base/skills/contexto-tecnobuild/assets/.
Cada plugin se instala por separado, así que las skills que arman PDF llevan su
propia copia. Este script mantiene esas copias iguales a la fuente.

Uso (desde la raíz del repo):
    python3 herramientas/sincronizar_marca.py            # copia
    python3 herramientas/sincronizar_marca.py --revisar  # solo revisa; código 1 si hay diferencias
"""
import filecmp
import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = os.path.join(RAIZ, "plugins/tecnobuild-base/skills/contexto-tecnobuild/assets")
# Skills que llevan copia de la marca: carpeta assets/ de cada una y qué archivos lleva
DESTINOS = {
    "plugins/cotizaciones/skills/cotizaciones-tecnobuild/assets": ["marca.json", "logo", "fuentes"],
    "plugins/cotizaciones/skills/cliente-a-proveedor/assets": ["marca.json", "logo", "fuentes"],
    "plugins/catalogos/skills/catalogos-tecnobuild/assets": ["marca.json", "logo", "fuentes", "estilos-base.css"],
}


def archivos(base, compartidos):
    for item in compartidos:
        ruta = os.path.join(base, item)
        if os.path.isdir(ruta):
            for nombre in sorted(os.listdir(ruta)):
                yield os.path.join(item, nombre)
        else:
            yield item


def main():
    revisar = "--revisar" in sys.argv
    diferencias = 0
    for destino, compartidos in DESTINOS.items():
        dst = os.path.join(RAIZ, destino)
        for rel in archivos(FUENTE, compartidos):
            a, b = os.path.join(FUENTE, rel), os.path.join(dst, rel)
            if os.path.exists(b) and filecmp.cmp(a, b, shallow=False):
                continue
            diferencias += 1
            if revisar:
                print("Distinto:", os.path.join(destino, rel))
            else:
                os.makedirs(os.path.dirname(b), exist_ok=True)
                shutil.copyfile(a, b)
                print("Copiado:", os.path.join(destino, rel))
    if revisar and diferencias:
        print(f"{diferencias} archivo(s) distintos. Corré sin --revisar para copiarlos.")
        sys.exit(1)
    print("Marca al día." if not diferencias else "Listo.")


if __name__ == "__main__":
    main()
