---
name: proveedor-a-costo
description: Calcula el costo landeado (costo local, costo puesto en obra) de una importación de TECNO.BUILD. En un mismo despacho entran productos de distintos proveedores, cada uno con su FOB, su cantidad y su posición arancelaria (NCM). Claude busca en internet la NCM de cada producto con sus derechos, tasa de estadística e IVA, y arma una página HTML interna que se recalcula sola al cambiar cualquier valor: CIF, tributos, percepciones, flete y gastos prorrateados, landed neto y con IVA por unidad y por m². Usar cuando alguien de TECNO.BUILD diga "costeá esta importación", "armá el costeo", "costo landeado", "costo local", "landed cost", "cuánto nos cuesta puesto en obra", "sumá este producto al costeo", "buscá la posición arancelaria", o mande la cotización de una fábrica para costearla.
---

# Del proveedor al costo landeado (costo local) · TECNO.BUILD

Etapa 2 del circuito de cotización. Toma lo que cotizó la fábrica y calcula cuánto le cuesta a TECNO.BUILD cada producto ya nacionalizado y en la obra. No suma ganancia y no arma nada para el cliente (eso es la etapa 3, `costo-a-cliente`).

Antes de empezar, usá la skill `contexto-tecnobuild` para la voz y lo que no se puede afirmar. No necesita instalar nada: solo Python 3 y un navegador.

## Reglas que nunca se rompen

1. **Un solo juego de valores.** Cada producto lleva un FOB y una cantidad: los de la factura comercial, que son los que se declaran en aduana. No se arman columnas de "FOB declarado" ni "cantidad declarada" distintas de las reales. Si alguien lo pide, explicá que declarar menos valor o cantidad que la real es una declaración inexacta ante la aduana (Código Aduanero) y no lo armes. El script lo rechaza.
2. **No inventar tasas ni costos.** Cada valor sale de una fuente: la fábrica (FOB, cantidad, CBM, peso), el forwarder (flete, seguro, gastos de origen), el despachante (gastos de destino, honorarios, percepciones, confirmación de la NCM), internet (NCM y sus porcentajes, con la URL) o el usuario. Si falta, queda vacío y va a la lista de faltantes. Nunca se completa en silencio.
3. **La NCM que busca Claude es una propuesta.** Se carga con `ncm_estado: "a confirmar"` y la fuente. Pasa a `"confirmada"` solo cuando el usuario dice que el despachante la validó.
4. **Fidelidad con la fábrica.** FOB y cantidades se copian tal cual del documento. Controlá que los subtotales y el total cierren antes de costear.
5. **Todo es interno.** El costeo, los nombres de fábricas y sus códigos nunca llegan al cliente. Los costeos reales no se suben a este repo.
6. Con el usuario, español rioplatense, de vos, frases cortas.

## Paso 1 · Datos del despacho

Si no los tenés, pedilos en un solo mensaje. Lo que falte puede quedar vacío y se completa después:

- Referencia u OP, fecha.
- **Flete internacional:** marítimo (CBM y USD por m³) o aéreo (kg y USD por kg), o el total que dio el forwarder.
- **Seguro:** % sobre el FOB.
- **Gastos en origen (USD):** armado de carga, guía o BL, THC.
- **Gastos en destino (USD):** TCA o terminal, documentos, gastos locales, honorarios del despachante, flete interno a la obra.
- **Percepciones:** % de Ganancias y de IIBB que indica el despachante, y si se suman al costo o se toman como crédito (por defecto, crédito).
- **Tipo de cambio:** oficial (para los tributos) y el que pagan por los dólares (si se deja vacío, igual al oficial).

## Paso 2 · Productos

Por cada producto el usuario da **proveedor, producto, cantidad y FOB unitario** (o manda la cotización de la fábrica y los sacás de ahí). Opcional: SKU, unidad y m² por unidad (para pisos y revestimientos).

Para cada producto, buscá la posición arancelaria según `references/ncm.md`:
1. Buscá en internet la NCM de 8 dígitos (con la descripción del material y el uso, no solo el nombre comercial).
2. Sacá de la misma fuente, o de otra oficial, el % de **derechos de importación (DIE)**, la **tasa de estadística** y la alícuota de **IVA** (21 % o 10,5 %).
3. El **IVA adicional** lo da el despachante. Si no lo tenés, queda vacío y va a faltantes.
4. Cargá la NCM con `ncm_fuente` (URL) y `ncm_estado: "a confirmar"`. Si dudás entre dos posiciones, poné la más probable y anotá la otra en faltantes.
5. Si la posición tiene licencias, intervenciones o certificaciones obligatorias, avisá en el chat.

## Paso 3 · Generar y mostrar

Guardá todo en `costeo.json` (formato en `references/esquema.md`) en la carpeta de trabajo de la operación y corré:

```bash
python3 scripts/armar_costeo.py costeo.json --salida CARPETA
```

Sale:
- `Costeo-{referencia}.html`: la página del costeo. Arriba, los datos del despacho; abajo, la tabla de productos y el costo por producto; al costado, el resumen. Cualquier valor se puede cambiar en la página y todo se recalcula al instante. Con **+ Agregar producto** se suman filas. Lo que falta queda en amarillo.
  - Los cambios se guardan en ese navegador. **Descargar datos** baja un `costeo-….json` con lo que se cambió: si el usuario te lo pasa, reemplazá `costeo.json` con ese archivo antes de seguir, así no se pierde nada.
  - **Imprimir** sirve para guardarla en PDF.
- `Costeo-{referencia}-faltantes.md`.
- El resumen por consola.

**Control contra la fábrica:** el script imprime ítems, unidades, FOB total y m². Compará con el total del documento de la fábrica antes de seguir. Si no cierra, revisá la carga, no el documento.

**Costeo incompleto:** si falta el flete o algún % de derechos, estadística o IVA, el resumen y la página lo avisan. Decilo siempre al mostrar los números: un landed sin flete ni tributos no sirve para cotizar.

**Cada vez que el usuario agrega o cambia algo** (un producto, un gasto, el tipo de cambio), actualizá `costeo.json`, volvé a correr el script y mostrá el resumen en el chat. No hace falta que lo pida.

El resumen se muestra así:

| | USD |
|---|---|
| FOB total | |
| CIF · valor en aduana | |
| Derechos + estadística | |
| IVA + IVA adicional | |
| Percepciones (Ganancias, IIBB) | |
| Flete, seguro y gastos | |
| **Landed neto total (sin IVA)** | |
| **Landed total c/ IVA** | |
| **Desembolso total** | |

Y debajo, por producto: landed neto unitario, con IVA y por m² si corresponde. Después, los faltantes (agrupados por NCM; los críticos, primero).

## Cómo calcula

Lo detalla `references/calculo.md`. En corto:

- CIF = FOB + flete prorrateado + seguro. Es la base de los derechos y la estadística.
- Base del IVA = CIF + derechos + estadística. Sobre esa base se calculan el IVA, el IVA adicional y las percepciones.
- Flete y gastos comunes se prorratean por % de FOB.
- Landed neto = FOB + flete + seguro + derechos + estadística + gastos prorrateados (+ percepciones si se marcaron como costo). El IVA no es costo: es crédito fiscal.
- Desembolso = todo lo que sale de caja, incluidos el IVA y las percepciones que después se recuperan.

## Al terminar

- Entregá la página (abrila o mandá el archivo) y el resumen. Recordá qué NCM siguen "a confirmar" y qué datos faltan.
- Si el usuario confirmó una NCM con el despachante para un producto que se repite, proponé sumarla a `references/ncm.md` (sin precios).

## Archivos

- `scripts/armar_costeo.py`: arma la página, la lista de faltantes y el resumen del chat.
- `assets/costeo.html`: la plantilla de la página. Su función `calcular()` y la del script hacen el mismo cálculo: si cambia una, se cambia la otra.
- `references/esquema.md`: formato de `costeo.json`.
- `references/ncm.md`: cómo buscar la posición arancelaria y sus tasas, y posiciones ya confirmadas.
- `references/calculo.md`: fórmulas del costeo.
