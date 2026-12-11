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

## Seleccionar antes de maquetar (10/12/2026)

La revisión de los catálogos de 11.2026 (barandas, herrajes, bachas, mamparas) mostró que salir con todo lo del proveedor confunde al cliente: 703 piezas de baranda en 55 páginas, 81 bisagras con 4 descripciones distintas. El cliente es el dueño de una desarrolladora: elige rápido o no elige.

- **Un modelo sale en el PDF solo si cumple las cuatro:** se vende para obra (edificios de muchas unidades), tiene foto propia y medida, se distingue a simple vista del de al lado y el texto dice en qué, y está confirmado en el maestro. El resto queda en el Excel con `Activo = No` y se cotiza a pedido.
- **Apuntar a 3–6 modelos por familia.** Las variantes de medida, color, terminación o mano (izquierda / derecha) van en la tabla del modelo, no como modelos aparte.
- **Unir en una familia las versiones de material y de niveles** (canastos de vidrio / aluminio, 2 / 3 niveles) con esa diferencia como columna. Por qué: herrajes tenía 8 pares de páginas casi iguales.
- **Vender sistemas, no piezas,** cuando el producto se arma con piezas (barandas: perfil U, spigots, postes y grampas, cable, aluminio). Las piezas sueltas van en una página de componentes.
- **Sin herramientas ni materia prima** (prensa hidráulica, cortacable, chapas y barras): no son terminaciones.
- **Un modelo sin foto no sale en el PDF.** El script lo avisa en `faltantes.md`. Por qué: había 35 listas de «otros modelos» con filas de solo código, y algunas se salían de la página.
- **Nunca se entrega un catálogo con fotos pendientes.** El script no genera el PDF si hay fotos en «Editar» o «Descartar» sin archivo editado (`--borrador` solo para revisar).
- **Sin notas de trabajo en los textos** («foto en cobre», «sin profundidad en el catálogo», «(tablas en catálogo)»). Si la foto muestra otra terminación, se escribe «En la foto: cobre».
- **Datos que no cierran dentro de una serie** (un ancho que salta, «grande» igual a «chico», un alto de 25 mm en una serie de 200) van como duda y el modelo queda en `Activo = No` hasta que el proveedor responda. Las cargas y prestaciones («hasta 300 kg») solo salen si están en la ficha de fábrica.

## Fotos: qué se edita y qué no

Solo hay que sacar dos cosas:
1. **Frases o leyendas sobreimpresas** (ej. textos en chino sobre la foto).
2. **Cualquier marca, logo o dato del proveedor.**

Las marcas de terceros en objetos de muestra (Coca-Cola, Midea, Gucci, packaging en chino) **pueden quedar**: no marcarlas como pendientes (24/11/2026: «las otras pueden quedar así, no te mates»).

Sí se evita (10/12/2026): **frutas y verduras sueltas dentro de las bachas**, tapa incluida. Delatan foto de catálogo de fábrica viejo; elegir otra foto del mismo modelo o recortar.

Si la leyenda está en un borde, se resuelve **recortando** (no hay IA para editar imágenes). Si su contenido aporta, se pasa a la descripción.

En la hoja Imagenes, «Editar» se usa solo para esos dos casos.

## Revisión antes de entregar (obligatoria)

En barandas aparecieron errores que se escaparon por revisar solo muestras: postes «sin foto» (el OCR no leyó los códigos), fotos con franjas blancas (la limpieza tapaba reflejos), recortes angostos, escaleras partidas en tiras, piezas de madera vacías y fotos de familia que no correspondían o repetidas. Cada error visible le resta profesionalismo al catálogo.

Por eso, antes de entregar:
1. **Hoja de contactos** con todas las fotos de modelos y todas las de familia (`scripts/mac/hoja_contactos.js`). Mirarla entera.
2. **Recorrer el PDF completo**, página por página. Además, extraer el texto de cada página: el pie («Medidas en milímetros…» y el número) tiene que ser lo último. Si aparece texto después, hay una tabla que se salió de la hoja.
3. Páginas con fotos de ambiente o piezas sin recuadro → recortes a mano en `datos/recortes-manuales.json`.
4. Códigos que el OCR no leyó → `reocr_mosaico.py`.
5. Una foto de familia **distinta** por familia, y que muestre ese producto.

## Herramientas de la Mac

- PDF del catálogo: Chrome headless. Chrome a veces sale con un código de error aunque el PDF quede bien; el script valida el archivo.
- `sips --cropOffset` no respeta el desplazamiento: recortar con `scripts/mac/recortar.js`.
- Leer y renderizar PDFs sin Python: `scripts/mac/pdf_a_png.js` (PDFKit). OCR: `scripts/mac/ocr.js` (Vision).
