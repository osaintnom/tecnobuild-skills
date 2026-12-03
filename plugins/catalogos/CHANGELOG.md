# Cambios

## 1.0.1 · 03/12/2026
- `rubros.json`: nuevo rubro Ventanas (`VN`) con categorías VC corredizas, VB de abrir (batientes), VO oscilobatientes y VF paños fijos. Tipos tomados del glosario de cotizaciones.

## 1.0.0 · 02/12/2026
- Pasa al repo `tecnobuild-skills` desde `Catalogos/PROCESAMIENTO/_sistema` (proceso usado en HNOSS 2026.8, GRAND 2025 y TAKA 2023).
- Los scripts, `rubros.json`, `proveedores.json` y la marca viven en la skill; la carpeta de trabajo `Catalogos/` queda fuera del repo y los scripts la encuentran solos (`scripts/rutas.py`, o `TB_CATALOGOS`).
- Criterios de fotos, menú visual y revisión (antes en notas sueltas) en `references/criterios.md`.
- Marca sincronizada desde `tecnobuild-base`: códigos en naranja `#A9520F` (antes `#BF5F1A`).
- Probada regenerando HNOSS 2026.8: Excel idéntico al original y catálogo de 41 páginas con `--compacto`.
