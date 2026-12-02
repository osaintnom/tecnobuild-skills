---
name: catalogos-tecnobuild
description: Convierte el catálogo PDF de un proveedor o fábrica en un catálogo propio de TECNO.BUILD (PDF A4 + HTML para Figma), con códigos TB, sin nada del proveedor y sin precios; arma el Excel por proveedor y el maestro de modelos. Usar cuando alguien de TECNO.BUILD diga "pasá este catálogo", "armá el catálogo de X", "proveedor nuevo", "extraé las imágenes del catálogo", "actualizá el maestro", "qué código TB sigue", o pregunte por rubros, categorías o códigos TB de productos.
---

# Catálogos TECNO.BUILD

Del PDF del proveedor a un catálogo con nuestra marca:

```
RAW/proveedor.pdf → imágenes y recortes → transcripción → familias TB → Excel del proveedor → maestro → PDF + Figma
```

Los scripts hacen los recortes, el Excel y el PDF. Vos leés las tablas, nombrás las familias, revisás las fotos y controlás el resultado.

Para voz, marca y lo que no se puede afirmar, seguí `contexto-tecnobuild` (plugin `tecnobuild-base`).

## La regla de oro

**Nada del proveedor llega al cliente:** ni su nombre, logo, códigos, contacto ni el nombre de los archivos. No se inventan datos: lo que falta es «A definir» y va a la hoja Dudas. El script del catálogo frena si encuentra una palabra de `PROVEEDOR-EDICION/datos/prohibidos.json` o un código del proveedor.

## Dónde está cada cosa

- **`$SK`** = la carpeta de esta skill. Los comandos usan `$SK/scripts/...`; reemplazalo por la ruta completa.
- **Carpeta de trabajo `Catalogos/`** (RAW, PROCESAMIENTO, ENTREGABLES, maestro): fuera del repo. Corré los comandos desde `Catalogos/PROCESAMIENTO` (los scripts la encuentran solos) o definí `TB_CATALOGOS`. Si no existe, preguntá dónde crearla.
- **Estándares en `datos/`:** `rubros.json` (rubros, categorías, colores) y `proveedores.json` (iniciales). Si hace falta una categoría, color o proveedor nuevo, **no lo agregues en una copia local**: proponé el cambio al repo `tecnobuild-skills` y avisá al usuario.
- **Requisitos:** Mac con Google Chrome. Si falta un paquete de Python, `sh $SK/scripts/instalar.sh`.

## Pasos

Detalle completo, con todos los comandos y opciones, en **`references/proceso.md`**. Leelo antes de empezar un catálogo.

1. **Recibir:** PDF en `RAW/` sin tocar. Carpeta `PROCESAMIENTO/PROVEEDOR-EDICION/`.
2. **Imágenes:** páginas a PNG, fotos originales sin recomprimir, recortes. Catálogos de piezas: una foto por modelo (OCR + `recortar_modelos.py` + `recortes_manuales.py` + `limpiar_textos.py`).
3. **Transcribir** las tablas a `PROVEEDOR-EDICION/datos/transcripcion.json`, tal cual. Lo raro va como duda.
4. **Nombrar** familias en `PROVEEDOR-EDICION/datos/familias-tb.json`: nombre genérico en español, descripción con hechos, código TB. Antes: `python3 $SK/scripts/consolidar_maestro.py --siguientes`.
5. **Excel del proveedor:** `python3 $SK/scripts/armar_excel.py PROVEEDOR-EDICION`. Después `consolidar_maestro.py` para el maestro (hoja Conflictos vacía).
6. **Fotos:** estado de cada una en la hoja Imagenes (Usar / Editar / Revisar / Duplicada / Descartar).
7. **Catálogo:** `python3 $SK/scripts/armar_catalogo.py PROVEEDOR-EDICION --edicion MM.AAAA --salida Catalogo-<Tema>-<AAAA.MM> --portada <CÓDIGO TB> [--compacto]`.
8. **Controlar** (abajo). 9. **Figma**, si lo piden.

## Antes de entregar

Seguí `references/criterios.md` → «Revisión antes de entregar». Como mínimo:
- El script terminó sin «ERROR control de marca» y `faltantes.md` no tiene fotos pendientes.
- Hoja de contactos con **todas** las fotos de modelos y de familia, mirada entera.
- PDF recorrido **página por página**: textos cortados, tablas sobre el pie, fotos vacías, cortadas, con franjas blancas o repetidas.
- Logos del proveedor dentro de las fotos (el script no ve adentro de las imágenes).
- Dudas importantes respondidas, o esos modelos en `Activo = No`.

Al entregar: ruta del PDF, páginas, familias y modelos, dudas abiertas y lo que quedó pendiente.

## Archivos

- `references/proceso.md` — paso a paso completo (para leer antes de empezar).
- `references/criterios.md` — decisiones de códigos, fotos, menú visual y revisión, con el porqué.
- `datos/rubros.json`, `datos/proveedores.json` — estándares compartidos.
- `scripts/` — `armar_excel.py`, `consolidar_maestro.py`, `armar_catalogo.py`, `recortar_modelos.py`, `recortes_manuales.py`, `reocr_mosaico.py`, `limpiar_textos.py`, `prefijar_proveedor.py`, `rutas.py` y `mac/` (OCR, PDF a PNG, recortes, hoja de contactos con herramientas de macOS).
- `assets/` — marca (copia de `tecnobuild-base`; se actualiza con `herramientas/sincronizar_marca.py` del repo).
