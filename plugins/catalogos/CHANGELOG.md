# Cambios

## 1.2.0 · 10/12/2026
- Criterios nuevos de la revisión de los catálogos 11.2026 en `references/criterios.md` → «Seleccionar antes de maquetar»: 3–6 modelos por familia, unir variantes de material y niveles, vender sistemas, sin herramientas ni materia prima, sin notas de trabajo, datos que no cierran como duda, sin frutas en las fotos de bachas.
- `armar_catalogo.py`:
  - Los modelos sin foto ya no salen en una lista «Otros modelos (sin foto)»: se avisan en `faltantes.md`. Esa lista era la que se salía de la página.
  - Nunca imprime «FOTO EN EDICIÓN». Con fotos pendientes no genera el PDF; `--borrador` lo genera para revisar, con la familia sin foto.
  - Página 2 «Quiénes somos» con `empresa.presentacion` y `empresa.oficinas` de `marca.json`.
  - Contratapa con `--cierre` («Contanos tu obra…» por defecto) y contacto: mail, WhatsApp y web si están en `marca.json`.
  - El índice ya no dice que «la tabla de cada página lista las medidas de todos los modelos» (no era cierto en las grillas).
  - La portada cuenta solo los modelos que salen en el PDF.
- Marca sincronizada: sin Shenzhen en las ciudades.

## 1.0.0 · 02/12/2026
- Pasa al repo `tecnobuild-skills` desde `Catalogos/PROCESAMIENTO/_sistema` (proceso usado en HNOSS 2026.8, GRAND 2025 y TAKA 2023).
- Los scripts, `rubros.json`, `proveedores.json` y la marca viven en la skill; la carpeta de trabajo `Catalogos/` queda fuera del repo y los scripts la encuentran solos (`scripts/rutas.py`, o `TB_CATALOGOS`).
- Criterios de fotos, menú visual y revisión (antes en notas sueltas) en `references/criterios.md`.
- Marca sincronizada desde `tecnobuild-base`: códigos en naranja `#A9520F` (antes `#BF5F1A`).
- Probada regenerando HNOSS 2026.8: Excel idéntico al original y catálogo de 41 páginas con `--compacto`.
