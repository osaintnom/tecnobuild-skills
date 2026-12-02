# Criterios de catálogos

Decisiones tomadas al hacer los primeros catálogos (HNOSS, GRAND, TAKA). Cada una dice por qué, para que se pueda discutir si cambia algo.

## Códigos TB

- El cliente ve **códigos TB con las iniciales del proveedor**: `TB-TK-PA02-050` (TK Taka, GR Grand, HN Hnoss, en `datos/proveedores.json`). Decidido el 25/11/2026, aunque las iniciales den una pista del origen.
- Formato: `TB-<proveedor 2 letras>-<familia: 2 letras + 2 dígitos>-<modelo>[-variantes]`. El rubro no va en el código.
- **Un código asignado no se cambia ni se reutiliza.**
- El código del proveedor va solo en las columnas grises internas del Excel.
- Antes de numerar familias nuevas: `consolidar_maestro.py --siguientes`. La numeración es única entre proveedores.

## Qué se entrega

- **PDF A4 + HTML para Figma**, con el mismo sistema visual que las cotizaciones.
- **Sin precios.** El Excel tiene columnas internas de costo y precio que nunca salen.
- **Un Excel por proveedor + un maestro** (`TB-modelos-MAESTRO.xlsx`) con todos los modelos, dividido por **rubro**.
- En la raíz de `Catalogos/` solo van RAW, ENTREGABLES, PROCESAMIENTO y el maestro. Nunca archivos sueltos (24/11/2026: no mezclar trabajo con lo que se entrega).

## El catálogo es un menú visual

- **Cada modelo lleva foto de referencia** y un texto que lo diferencie (nombre de pieza, medida). Si varios modelos son iguales, se deja uno.
- **Nunca** entregar tablas de solo códigos con el mismo detalle repetido.
  - Por qué: el catálogo de barandas salió con 700 códigos sin fotos; se perdió información valiosa y no se veía profesional (25/11/2026).
- Portada: foto de buena resolución que cubra toda la página.
- Catálogos con muchos elementos o repetidos: **resumir páginas** (`--compacto`, juntar familias chicas, unir casi iguales en `familias-tb.json`).

## Fotos: qué se edita y qué no

Solo hay que sacar dos cosas:
1. **Frases o leyendas sobreimpresas** (ej. textos en chino sobre la foto).
2. **Cualquier marca, logo o dato del proveedor.**

Las marcas de terceros en objetos de muestra (Coca-Cola, Midea, Gucci, packaging en chino) **pueden quedar**: no marcarlas como pendientes (24/11/2026: «las otras pueden quedar así, no te mates»).

Si la leyenda está en un borde, se resuelve **recortando** (no hay IA para editar imágenes). Si su contenido aporta, se pasa a la descripción.

En la hoja Imagenes, «Editar» se usa solo para esos dos casos.

## Revisión antes de entregar (obligatoria)

En barandas aparecieron errores que se escaparon por revisar solo muestras: postes «sin foto» (el OCR no leyó los códigos), fotos con franjas blancas (la limpieza tapaba reflejos), recortes angostos, escaleras partidas en tiras, piezas de madera vacías y fotos de familia que no correspondían o repetidas. Cada error visible le resta profesionalismo al catálogo.

Por eso, antes de entregar:
1. **Hoja de contactos** con todas las fotos de modelos y todas las de familia (`scripts/mac/hoja_contactos.js`). Mirarla entera.
2. **Recorrer el PDF completo**, página por página.
3. Páginas con fotos de ambiente o piezas sin recuadro → recortes a mano en `datos/recortes-manuales.json`.
4. Códigos que el OCR no leyó → `reocr_mosaico.py`.
5. Una foto de familia **distinta** por familia, y que muestre ese producto.

## Herramientas de la Mac

- PDF del catálogo: Chrome headless. Chrome a veces sale con un código de error aunque el PDF quede bien; el script valida el archivo.
- `sips --cropOffset` no respeta el desplazamiento: recortar con `scripts/mac/recortar.js`.
- Leer y renderizar PDFs sin Python: `scripts/mac/pdf_a_png.js` (PDFKit). OCR: `scripts/mac/ocr.js` (Vision).
