# Cambios

## 0.3.1 · 03/12/2026

- Nuevo rubro **Ventanas** (`VN`) con categorías VC corredizas, VB de abrir, VO oscilobatientes y VF paños fijos (`catalogos` 1.0.1).
- `tecnobuild-base` 0.1.3: ventanas suma a las categorías de la empresa.

## 0.3.0 · 02/12/2026

- Nuevo plugin `catalogos` 1.0.0, migrado de `Catalogos/PROCESAMIENTO/_sistema`. Detalle en `plugins/catalogos/CHANGELOG.md`.
- `rubros.json` y `proveedores.json` pasan a ser estándar del repo (se cambian con revisión, como todo lo demás).
- `sincronizar_marca.py` también mantiene la marca de catálogos.

## 0.2.0 · 02/12/2026

- Nuevo plugin `cotizaciones` 2.1.0, migrado de la skill v2.0.0 (zip). Detalle en `plugins/cotizaciones/CHANGELOG.md`.
- `herramientas/sincronizar_marca.py`: copia logo, fuentes y `marca.json` de `tecnobuild-base` a las skills que arman PDF.
- `tecnobuild-base`: aclarado que los plazos de una cotización salen del Excel de cada obra; códigos en naranja `#A9520F` en `estilos-base.css`.
- Instructivo para personas en `procesos/cotizaciones.md`.

## 0.1.0 · 02/12/2026

- Repo creado como marketplace de plugins de Claude Code.
- `tecnobuild-base` 0.1.0: skill `contexto-tecnobuild` con empresa, voz y tono, identidad visual, códigos TB y archivos de marca (logo, fuentes, `marca.json`).
  - Naranja de botón unificado en `#B5591A` (la web ya lo usaba; cotizaciones y catálogos todavía usan `#BF5F1A`).
