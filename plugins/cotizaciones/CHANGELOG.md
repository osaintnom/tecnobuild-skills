# Cambios

## 2.3.0 · 16/12/2026
- Nueva skill `proveedor-a-costo`: costo landeado (costo local) de una importación, etapa 2 del circuito.
  - Varios proveedores y posiciones arancelarias en un mismo despacho. Claude busca la NCM de cada producto con sus derechos, estadística e IVA, y la deja "a confirmar" con el despachante.
  - Página HTML interna que se recalcula sola al cambiar cualquier valor: datos del despacho (flete aéreo o marítimo, seguro, gastos en origen y destino, percepciones, tipo de cambio), tabla de productos, costo por producto (CIF, tributos, prorrateo por % de FOB, landed neto y con IVA por unidad y por m², costo en pesos) y resumen al costado. Se pueden sumar productos en la página y descargar los datos para seguir con Claude.
  - Lista de faltantes y resumen en el chat, que se actualiza con cada cambio.
  - Un solo FOB y una sola cantidad por producto (los de la factura comercial). El script rechaza campos "declarados".
  - Probada con datos ficticios (el resumen del script y la página dan los mismos números) y con una cotización real de aberturas: 9 ítems, 26 unidades y 115,35 m², que cierran con el documento de la fábrica.
  - Faltantes agrupados por NCM, aviso de costeo incompleto cuando falta el flete o algún tributo, y control de ítems, unidades, FOB y m² contra la fábrica.

## 2.2.0 · 16/12/2026
- Nueva skill `cliente-a-proveedor`: arma el pedido de cotización (RFQ) a la fábrica en China, el camino de ida del circuito.
  - Cuestionario obligatorio antes de armar (rubro, qué planillas y planos entran, proyecto, ciudad, OP, proveedor, fecha límite, datos a ocultar). Sin respuestas, el script no genera nada.
  - Página 1 fija para todos los rubros, en inglés y chino simplificado: `PROYECTO · CIUDAD`, rubro, referencia, fechas, Remarks con 8 General rules y el recuadro Specific rules en blanco (lo completa el equipo a mano).
  - Desde la página 2, Anexo A.1, A.2…: planos traducidos dentro del dibujo y planillas del cliente traducidas al inglés con glosario fijo. Controla celda por celda que no cambien números y que subtotales y totales cierren.
  - No genera Excel de respuesta: cada fábrica cotiza en su formato.
  - Probada con la planilla de carpinterías de una obra real (no se incluye en el repo por tener datos del cliente).

## 2.1.1 · 10/12/2026
- Marca sincronizada desde `tecnobuild-base`: el pie ya no nombra Shenzhen como oficina (es zona de fábricas).

## 2.1.0 · 02/12/2026
- Pasa al repo `tecnobuild-skills` como plugin `cotizaciones` de Claude Code.
- Funciona en Claude Code: los archivos salen en la carpeta de trabajo; `scripts/instalar.sh` y `requirements.txt` para las dependencias.
- Sin Playwright, el PDF se genera con Google Chrome instalado (avisa que los desbordes no se revisaron).
- En Mac, los planos en PDF se convierten con PDFKit, sin instalar nada (`scripts/mac_pdf_a_png.js`).
- Usa `contexto-tecnobuild` como fuente de voz y marca; `marca.json`, logo y fuentes se sincronizan desde `tecnobuild-base`.
- Códigos de ítem en naranja `#A9520F` (antes `#BF5F1A`), para que se lean bien en letra chica sobre blanco.
- Los ejemplos 0016 y 0018 salen de la skill porque tienen cliente y precios reales.
- Probada con las cotizaciones 0016 y 0018, con planos.

## 2.0.0 · 19.11.2026
- Una sola skill: une cotizacion-tecnobuild 1.1.0 y proveedor-a-excel-tecnobuild 1.0.0.
- Nuevo camino "Plantilla": entrega el Excel modelo vacío y, si falta, lo crea de cero (scripts/plantilla.py).
- Tabla para elegir el camino: plantilla, proveedor → Excel, Excel → PDF, texto → Excel → PDF.

## 1.1.0 · 18.11.2026
- Excel modelo v2.1: columna interna "Imagen proveedor" (lee también v2.0).
- Si un ítem no tiene plano del cliente, usa la imagen del proveedor y avisa.
- Si adjuntan una cotización de fábrica, deriva a la skill proveedor-a-excel-tecnobuild y frena hasta que se carguen los precios.

## 1.0.2 · 18.11.2026
- Todas las opciones se muestran en tabla (antes, con hasta 4 ítems salían fichas). Las especificaciones van dentro de la fila.
- Con hasta 4 ítems, la miniatura del plano es más grande.

## 1.0.1 · 18.11.2026
- Pasos completos para subir a Figma (references/figma.md) y script de envío (scripts/subir_figma.py).
- Si el entorno no llega a Figma, la skill avisa y entrega el HTML sin reintentar.

## 1.0.0 · 18.11.2026
- Primera versión. Excel modelo v2.0 (hoja Cotización + Configuración).
- Portada + una página por opción (tabla o fichas) + anexo de planos opcional.
- Totales con redondeo a unidades y conversión a pesos.
- Lista de faltantes, valores por defecto y avisos.
- Marca incluida (fuentes, logo, colores). Probada con las cotizaciones 0016 y 0018.
