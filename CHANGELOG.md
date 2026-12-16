# Cambios

## 0.7.0 · 16/12/2026

- `cotizaciones` 2.3.0: nueva skill `proveedor-a-costo` (costo landeado o costo local de la importación). Detalle en `plugins/cotizaciones/CHANGELOG.md`.

## 0.6.0 · 16/12/2026

- `cotizaciones` 2.2.0: nueva skill `cliente-a-proveedor` (pedido de cotización a la fábrica). Detalle en `plugins/cotizaciones/CHANGELOG.md`.
- `sincronizar_marca.py` también mantiene la marca de `cliente-a-proveedor`.
- Instructivo para personas en `procesos/cliente-a-proveedor.md`.

## 0.5.0 · 10/12/2026

- `tecnobuild-base` 0.1.4: `marca.json` sin Shenzhen en `ciudades` (contradecía `references/empresa.md`: es zona de fábricas, no oficina). Suma `web`, `whatsapp` (vacío hasta que se confirme), `presentacion` y `oficinas`.
- `catalogos` 1.2.0: criterios de selección y arreglos del script tras revisar los catálogos 11.2026. Detalle en `plugins/catalogos/CHANGELOG.md`.
- `cotizaciones` 2.1.1: marca sincronizada.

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
