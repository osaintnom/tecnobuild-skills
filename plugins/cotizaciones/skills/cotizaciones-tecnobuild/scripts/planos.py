"""Convierte una página de un plano (PDF o imagen) en una imagen recortada para la cotización."""
import os
import shutil
import subprocess
import unicodedata

from PIL import Image, ImageChops

EXT_IMAGEN = {".png", ".jpg", ".jpeg"}


def _norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalnum())


def buscar(nombre, carpetas):
    """Busca un archivo por nombre en las carpetas, sin importar mayúsculas, acentos ni espacios."""
    if not nombre:
        return None
    objetivo = _norm(os.path.splitext(nombre)[0])
    candidatos = []
    for c in carpetas:
        if not c or not os.path.isdir(c):
            continue
        for raiz, _, archivos in os.walk(c):
            for a in archivos:
                base, ext = os.path.splitext(a)
                if ext.lower() not in {".pdf"} | EXT_IMAGEN:
                    continue
                nb = _norm(base)
                if nb == objetivo:
                    return os.path.join(raiz, a)
                if objetivo in nb or nb in objetivo:
                    candidatos.append(os.path.join(raiz, a))
    return candidatos[0] if len(candidatos) == 1 else None


def _render_pdf(ruta, pagina, salida_base, dpi=170):
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-f", str(pagina), "-l", str(pagina), "-singlefile", ruta, salida_base],
                       check=True, capture_output=True)
        return salida_base + ".png"
    try:
        import pypdfium2 as pdfium  # noqa: PLC0415

        pdf = pdfium.PdfDocument(ruta)
        img = pdf[pagina - 1].render(scale=dpi / 72).to_pil()
        img.save(salida_base + ".png")
        return salida_base + ".png"
    except ImportError:
        pass
    try:
        import fitz  # noqa: PLC0415

        doc = fitz.open(ruta)
        doc[pagina - 1].get_pixmap(dpi=dpi).save(salida_base + ".png")
        return salida_base + ".png"
    except ImportError:
        pass
    if shutil.which("osascript"):  # macOS: PDFKit, sin instalar nada
        js = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mac_pdf_a_png.js")
        subprocess.run(["osascript", "-l", "JavaScript", js, ruta, str(pagina), salida_base + ".png", str(dpi)],
                       check=True, capture_output=True, timeout=120)
        if os.path.exists(salida_base + ".png"):
            return salida_base + ".png"
    # Último recurso: Chrome vía Playwright no rasteriza PDF; LibreOffice solo exporta la primera página.
    if pagina == 1 and shutil.which("soffice"):
        outdir = os.path.dirname(salida_base)
        subprocess.run(["soffice", "--headless", "--convert-to", "png", "--outdir", outdir, ruta], check=True, capture_output=True, timeout=120)
        gen = os.path.join(outdir, os.path.splitext(os.path.basename(ruta))[0] + ".png")
        os.replace(gen, salida_base + ".png")
        return salida_base + ".png"
    raise RuntimeError("No hay herramienta para convertir PDF a imagen (pdftoppm, pypdfium2, PyMuPDF, PDFKit de macOS o LibreOffice).")


def _recortar_blanco(img, margen=12):
    fondo = Image.new(img.mode, img.size, (255, 255, 255))
    caja = ImageChops.difference(img, fondo).getbbox()
    if not caja:
        return img
    x0, y0, x1, y1 = caja
    return img.crop((max(0, x0 - margen), max(0, y0 - margen), min(img.width, x1 + margen), min(img.height, y1 + margen)))


def imagen_de_plano(ruta, pagina, recorte, salida_base):
    """Devuelve la ruta de un JPG listo para usar. recorte: 'izq, arriba, der, abajo' en % o None."""
    ext = os.path.splitext(ruta)[1].lower()
    png = ruta if ext in EXT_IMAGEN else _render_pdf(ruta, pagina, salida_base)
    img = Image.open(png).convert("RGB")
    if recorte:
        try:
            x0, y0, x1, y1 = [float(v) for v in recorte.replace(";", ",").split(",")]
            w, h = img.size
            img = img.crop((int(w * x0 / 100), int(h * y0 / 100), int(w * x1 / 100), int(h * y1 / 100)))
        except ValueError:
            raise ValueError(f"Recorte inválido: {recorte!r}. Formato: izquierda, arriba, derecha, abajo (en %).")
    img = _recortar_blanco(img)
    img.thumbnail((1400, 1000))
    salida = salida_base + ".jpg"
    img.save(salida, "JPEG", quality=88)
    return salida
