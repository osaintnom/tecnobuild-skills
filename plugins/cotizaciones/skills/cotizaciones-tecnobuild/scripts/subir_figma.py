"""Envía el HTML de la cotización a Figma (paso de red de html_to_figma).

Uso: python3 subir_figma.py SUBMIT_URL RUTA_HTML

SUBMIT_URL es la URL de un solo uso que devuelve la herramienta de Figma `html_to_figma`
(con cssSelector=".page"). Imprime la respuesta de Figma: URL del archivo e IDs de los frames.
Código 3 = no hay acceso de red a mcp.figma.com (por ejemplo, en Claude.ai sin el dominio habilitado).
"""
import json
import sys
import urllib.error
import urllib.request


def main():
    url, ruta = sys.argv[1], sys.argv[2]
    with open(ruta, "rb") as f:
        datos = f.read()
    req = urllib.request.Request(url, data=datos, method="POST", headers={"Content-Type": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            cuerpo = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        print(f"ERROR HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
        sys.exit(2)
    except (urllib.error.URLError, OSError) as e:
        print(f"SIN ACCESO A FIGMA: {e}. Este entorno no puede llegar a mcp.figma.com.")
        sys.exit(3)
    try:
        print(json.dumps(json.loads(cuerpo), ensure_ascii=False, indent=2))
    except json.JSONDecodeError:
        print(cuerpo[:1000])


if __name__ == "__main__":
    main()
