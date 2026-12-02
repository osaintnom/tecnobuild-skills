"""Excel modelo TECNO.BUILD → cotización en PDF (+ HTML para Figma + lista de faltantes).

Uso:
    python3 cotizar.py EXCEL [--planos CARPETA ...] [--salida CARPETA]

Salida (en la carpeta de salida):
    TECNOBUILD-Cotizacion-{N°}-{cliente}.pdf
    TECNOBUILD-Cotizacion-{N°}-{cliente}.html   (para importar a Figma)
    faltantes-{N°}.md                            (qué falta, qué se asumió, avisos)
Código de salida 0 = PDF generado (puede tener faltantes); 2 = error que impide generar.
"""
import argparse
import os
import re
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import leer_excel  # noqa: E402
import planos  # noqa: E402
import plantilla_html  # noqa: E402

ASSETS = os.path.normpath(os.path.join(AQUI, "..", "assets"))


def carpeta_salida(arg):
    if arg:
        out = arg
    elif os.path.isdir("/mnt/user-data/outputs"):
        out = "/mnt/user-data/outputs"
    else:
        out = os.getcwd()
    os.makedirs(out, exist_ok=True)
    return out


def preparar_planos(datos, carpetas, avisos, tmp):
    con_img_prov = []
    for o in datos["opciones"]:
        for it in o["items"]:
            if not it["plano_archivo"]:
                if it.get("imagen_proveedor"):
                    ruta = planos.buscar(it["imagen_proveedor"], carpetas)
                    if ruta:
                        it["imagen"] = planos.imagen_de_plano(ruta, 1, None, os.path.join(tmp, f"prov-{o['n']}-{it['fila']}"))
                        con_img_prov.append(it["nombre"] or "?")
                    else:
                        avisos.append(("falta", f"Imagen del proveedor '{it['imagen_proveedor']}' ({it['nombre']}): no se encontró el archivo."))
                continue
            ruta = planos.buscar(it["plano_archivo"], carpetas)
            if not ruta:
                avisos.append(("falta", f"Plano '{it['plano_archivo']}' ({it['nombre']}): no se encontró el archivo. El ítem va sin dibujo."))
                continue
            base = os.path.join(tmp, f"plano-{o['n']}-{it['fila']}")
            try:
                it["imagen"] = planos.imagen_de_plano(ruta, it["plano_pagina"], it["plano_recorte"], base)
            except Exception as e:  # noqa: BLE001
                avisos.append(("error", f"Plano de {it['nombre']}: {e}"))
    if con_img_prov:
        avisos.append(("aviso", f"{len(con_img_prov)} ítem(s) sin plano del cliente usan la imagen del proveedor: "
                       + ", ".join(dict.fromkeys(con_img_prov)) + ". Revisá que no tengan logo, rótulos en otro idioma ni datos de la fábrica."))


CHROME_MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def _pdf_con_chrome(ruta_html, ruta_pdf):
    """Plan B sin Playwright: Chrome instalado, en modo headless. No puede revisar desbordes."""
    import shutil
    import subprocess

    chrome = next((x for x in (os.environ.get("TB_CHROME"), CHROME_MAC, shutil.which("google-chrome"),
                               shutil.which("chromium")) if x and os.path.exists(x)), None)
    if not chrome:
        raise RuntimeError("No hay Playwright ni Google Chrome para generar el PDF. Corré scripts/instalar.sh.")
    if os.path.exists(ruta_pdf):
        os.remove(ruta_pdf)
    # Chrome a veces termina con código distinto de 0 aunque el PDF quede bien: se valida el archivo.
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=5000", f"--print-to-pdf={ruta_pdf}", "file://" + ruta_html],
                   capture_output=True, timeout=120)
    if not os.path.exists(ruta_pdf) or os.path.getsize(ruta_pdf) < 1000:
        raise RuntimeError("Chrome no generó el PDF.")
    return None  # None = desbordes sin revisar


def pdf_desde_html(ruta_html, ruta_pdf):
    """Genera el PDF con Chrome (Playwright). Devuelve las páginas con contenido desbordado.

    Sin Playwright usa Chrome directo y devuelve None (no se pudieron revisar los desbordes).
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return _pdf_con_chrome(ruta_html, ruta_pdf)

    with sync_playwright() as p:
        b = None
        intentos = [{}, {"channel": "chrome"}] + [{"executable_path": x} for x in (
            os.environ.get("TB_CHROME"), "/usr/bin/google-chrome", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome") if x and os.path.exists(x)]
        for kw in intentos:
            try:
                b = p.chromium.launch(**kw)
                break
            except Exception:  # noqa: BLE001
                continue
        if b is None:
            raise RuntimeError("No se pudo abrir Chrome/Chromium para generar el PDF.")
        pg = b.new_page(viewport={"width": 900, "height": 1200})
        pg.goto("file://" + ruta_html)
        pg.evaluate("document.fonts.ready")
        desbordes = pg.evaluate("""() => [...document.querySelectorAll('.page')].map((p, i) => {
            const f = p.querySelector('.foot'); if (!f) return null;
            const lim = f.getBoundingClientRect().top - 4;
            const malos = [...p.children].filter(c => c !== f && c.getBoundingClientRect().bottom > lim);
            return malos.length ? i + 1 : null; }).filter(Boolean)""")
        pg.pdf(path=ruta_pdf, prefer_css_page_size=True, print_background=True)
        b.close()
    return desbordes


def informe(datos, avisos, archivos):
    cot = datos["cotizacion"]
    grupos = {"error": "Errores", "falta": "Faltantes (quedaron como 'A definir' u omitidos)", "defecto": "Valores por defecto usados", "aviso": "Avisos"}
    lineas = [f"# Cotización {plantilla_html.numero(cot)} · {cot.get('cliente') or ''}", ""]
    for o in datos["opciones"]:
        tot = f"USD {plantilla_html.usd(o['total'])}" if o["total"] is not None else "USD A DEFINIR"
        ars = f" · ARS {plantilla_html.plata(o['total_ars'], 0)}" if o.get("total_ars") is not None else ""
        extra = f" (subtotal {plantilla_html.plata(o['subtotal'])}, redondeo {plantilla_html.signo(o['redondeo'])})" if o["total"] is not None else ""
        lineas.append(f"- Opción {o['n']} · {o['nombre']}: **{tot}**{ars}{extra}")
    lineas.append("")
    for tipo, titulo in grupos.items():
        xs = [m for t, m in avisos if t == tipo]
        if xs:
            lineas += [f"## {titulo}", *[f"- {m}" for m in xs], ""]
    if not avisos:
        lineas += ["Sin faltantes ni avisos.", ""]
    lineas += ["## Archivos", *[f"- {a}" for a in archivos]]
    return "\n".join(lineas)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("excel")
    ap.add_argument("--planos", nargs="*", default=[], help="Carpetas donde buscar los planos (PDF o imágenes).")
    ap.add_argument("--salida")
    a = ap.parse_args()

    out = carpeta_salida(a.salida)
    try:
        datos, avisos = leer_excel.leer(a.excel)
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(2)
    leer_excel.calcular(datos)

    carpetas = a.planos or [os.path.dirname(os.path.abspath(a.excel)), "/mnt/user-data/uploads", "/mnt/user-data/outputs"]
    tmp = tempfile.mkdtemp(prefix="tb-")
    preparar_planos(datos, carpetas, avisos, tmp)

    cot = datos["cotizacion"]
    cliente = re.sub(r"[^A-Za-z0-9]+", "-", cot.get("cliente") or "cliente").strip("-")
    base = f"TECNOBUILD-Cotizacion-{plantilla_html.numero(cot)}-{cliente}"
    html, n_pags = plantilla_html.documento(datos)
    html_local = html.replace("url(fuentes/", "url(file://" + os.path.join(ASSETS, "fuentes") + "/")
    ruta_html_tmp = os.path.join(tmp, base + ".html")
    with open(ruta_html_tmp, "w", encoding="utf-8") as f:
        f.write(html_local)
    ruta_pdf = os.path.join(out, base + ".pdf")
    desbordes = pdf_desde_html(ruta_html_tmp, ruta_pdf)
    with open(os.path.join(out, base + ".html"), "w", encoding="utf-8") as f:
        f.write(html)  # para importar a Figma (Figma usa sus propias fuentes Archivo, Inter e IBM Plex Mono)
    if desbordes is None:
        avisos.append(("aviso", "PDF generado con Chrome sin Playwright: no se revisó si el contenido se pasa del pie. "
                                "Revisá el PDF página por página."))
    elif desbordes:
        avisos.append(("error", f"Diagramación: el contenido se pasa del pie en la(s) página(s) {desbordes}. Revisar el PDF."))

    archivos = [ruta_pdf, os.path.join(out, base + ".html")]
    ruta_inf = os.path.join(out, f"faltantes-{plantilla_html.numero(cot)}.md")
    texto = informe(datos, avisos, archivos)
    with open(ruta_inf, "w", encoding="utf-8") as f:
        f.write(texto)
    print(texto)
    print(f"\nPáginas: {n_pags}\nInforme: {ruta_inf}")


if __name__ == "__main__":
    main()
