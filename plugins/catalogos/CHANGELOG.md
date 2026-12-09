# Cambios

## 1.1.0 · 09/12/2026
- `rubros.json`: nuevo rubro **AV Aberturas** (orden 6; el 5 queda para Pisos y revestimientos) con las categorías **VB** batientes de PVC, **VC** corredizas de PVC, **LC** corredizas de aluminio y **LA** de abrir de aluminio. Se usaron en los catálogos de aberturas de PVC y de aluminio 2026.12.
- `proceso.md`: tabla de rubros actualizada y nueva sección «Catálogos que no son de piezas» (script propio por proveedor que reutiliza la skill) con la decisión del 09/12/2026: en aberturas no se habla de aislación térmica ni acústica, y los valores de ensayo quedan en el Excel.

## 1.0.0 · 02/12/2026
- Pasa al repo `tecnobuild-skills` desde `Catalogos/PROCESAMIENTO/_sistema` (proceso usado en HNOSS 2026.8, GRAND 2025 y TAKA 2023).
- Los scripts, `rubros.json`, `proveedores.json` y la marca viven en la skill; la carpeta de trabajo `Catalogos/` queda fuera del repo y los scripts la encuentran solos (`scripts/rutas.py`, o `TB_CATALOGOS`).
- Criterios de fotos, menú visual y revisión (antes en notas sueltas) en `references/criterios.md`.
- Marca sincronizada desde `tecnobuild-base`: códigos en naranja `#A9520F` (antes `#BF5F1A`).
- Probada regenerando HNOSS 2026.8: Excel idéntico al original y catálogo de 41 páginas con `--compacto`.
