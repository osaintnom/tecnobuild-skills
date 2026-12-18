# proveedor-a-costo · Etapa 2: costo puesto en obra

> **En armado.** Esta carpeta todavía no es una skill: no tiene `SKILL.md`, así que Claude no la carga. Este archivo junta lo que definimos hasta ahora (16/12/2026) para que cualquiera pueda seguir trabajando.

## Dónde encaja

El circuito de cotización tiene tres etapas:

| # | Etapa | Skill | Estado |
|---|---|---|---|
| 1 | Pedido a la fábrica | `cliente-a-proveedor` | ✅ hecha |
| 2 | **Costo puesto en obra** | **`proveedor-a-costo`** | 🚧 en armado |
| 3 | Cotización al cliente | `costo-a-cliente` | 🚧 en armado |

Ya no hay una etapa de relevamiento aparte. Cada etapa pregunta en su propio cuestionario lo que necesita. A esta le toca preguntar dónde queda la obra.

```mermaid
flowchart LR
    A[/"Cotización de la fábrica<br/>FOB en USD, en su formato"/] --> E["proveedor-a-costo"]
    B[/"Flete y CBM del forwarder<br/>despachante e impuestos<br/>tipo de cambio · zona de obra"/] --> E
    E --> C[/"Costo puesto en obra por producto<br/>por unidad y por m²<br/>USO INTERNO"/]
    E --> D[/"Faltantes y dudas<br/>para pedirle a la fábrica"/]
    C --> F["costo-a-cliente"]
```

## Qué hace

Toma la respuesta de la fábrica y calcula **cuánto le cuesta a TECNO.BUILD cada producto, ya nacionalizado y en la obra**. Es el paso entre el precio FOB y el precio de venta. No pone margen ni arma nada para el cliente.

## Entradas

- **Cotización de la fábrica:** PDF o Excel, en inglés y en el formato que use cada fábrica. No todas contestan igual.
- **Planos y planillas del cliente**, para validar en el paso 0 que la fábrica cotizó lo que se pidió.
- **Datos de nacionalización:** flete internacional y CBM (los da el forwarder), gastos del despachante, impuestos y tasas, y gastos de puerto y terminal.
- **Tipo de cambio.**
- **Zona de la obra**, para el flete hasta la obra.

## Salidas

Solo se generan archivos para lo que se entrega. Los controles, los faltantes y las dudas van al chat.

- **`OP-XXXX costeo.html`:** la página de costeo de la operación, para que la persona complete flete y gastos.
- **`OP-XXXX costo.json`:** el costo por producto, por unidad y por m². Es el traspaso a `costo-a-cliente` (formato más abajo).
- Todo es **interno**. El costo, el nombre de la fábrica y sus códigos nunca llegan al cliente.

## Pasos (propuesta, 18/12/2026)

Cada paso sigue la receta de `plantillas/nueva-skill/SKILL.md`.

| Paso | Qué hace | Entrada | Salida |
|---|---|---|---|
| **0 Validar** | Compara ítem por ítem lo cotizado con lo pedido: tipos, cantidades, medidas, apertura, especificación, desvíos marcados, totales de unidades y m², y si trae CBM, Incoterm, puerto y plazo (reglas 5 y 7 del RFQ). | Archivo de la fábrica + planos y planillas del cliente (y el `RFQ.pdf` de la OP, si está) | **En el chat:** «coincide» o la lista de lo que no coincide y qué pedirle a la fábrica |
| 1 Cuestionario | Pregunta lo que no está en los documentos. | Respuesta de la fábrica validada | En el chat: OP, zona de obra, opciones a costear, tipo de cambio, Incoterm |
| 2 Leer la fábrica | Pasa cada ítem a una tabla, fiel al documento. | Archivo de la fábrica | Datos de trabajo (no se entregan): por ítem tipo, medidas, cantidad, m², FOB unitario y opción; total de la fábrica |
| 3 NCM y tasas | Propone posición arancelaria y porcentajes, «a confirmar». | Ítems del paso 2 | Ítems con NCM y % |
| 4 Armar página | Genera la página de costeo de esa OP, con su propio nombre de guardado. | Ítems con NCM | `OP-XXXX costeo.html` |
| 5 Completar | La persona carga lo que saben el forwarder y el despachante. | `costeo.html` + cotización del forwarder y del despachante | «Descargar datos» |
| 6 Cerrar | Recalcula, controla contra el total de la fábrica y frena si falta algo crítico. | Datos descargados | `OP-XXXX costo.json` |

**El paso 0 es bloqueante.** Si la cotización no coincide con lo pedido, la etapa no sigue hasta tener una cotización corregida de la fábrica. Qué se le pide a la fábrica lo decide la persona.

**Excepción: las medidas.** Una diferencia de medida entre lo cotizado y el plano no frena: se informa en el chat como **advertencia**, con el tipo, la medida pedida y la cotizada (definido el 18/12/2026).

## Traspaso a la etapa 3: `costo.json` (propuesta)

```
op, fecha, tipo_cambio, incoterm
opciones:  [{nombre: "con RPT"}, {nombre: "sin RPT"}]
productos: [{tipo: "PV1", descripcion, ancho_mm, alto_mm, cantidad,
             m2, opcion, costo_unitario_usd, costo_m2_usd}]
total_costo_usd, faltantes, estado: "completo" | "con estimados"
```

No lleva el nombre de la fábrica ni sus códigos: la etapa 3 no los necesita y así no se cuelan en el PDF del cliente.

## Lo que vimos en una respuesta real (ventanas, 12/2026)

Respondió una fábrica de ventanas al RFQ que generó `cliente-a-proveedor`. El caso sirve para ver qué tiene que aguantar la skill:

- **Precio FOB en USD por ítem**, con ancho y alto en mm, cantidad, perfil, vidrio y herrajes. El total de m² viene en el documento.
- **Dos opciones en páginas separadas** (con y sin ruptura de puente térmico), sin rotular.
- Condiciones de la fábrica: 30 % de anticipo y 70 % antes del embarque. Entrega en unos 45 días desde el pago.
- **Faltaba:** puerto, CBM (la regla 7 del RFQ lo pide como obligatorio), peso, desvíos marcados y validez.
- **Traía datos bancarios de la fábrica.** No se usan, no se guardan y no se copian a ningún archivo.

Los precios de ese caso no están en el repo (regla 4 de `CONTRIBUIR.md`).

## Reglas ya definidas

- **No inventar tasas ni costos.** Cada valor sale de una fuente: la fábrica, el forwarder, el despachante o el usuario. Si falta un valor, se pregunta o se marca como estimado, nunca se completa en silencio.
- **Fidelidad con la fábrica:** los números del FOB se copian tal cual y se controla que los subtotales y el total cierren con el documento.
- **Cuestionario obligatorio antes de calcular**, igual que en `cliente-a-proveedor`.
- **Validar antes de costear (paso 0):** si la cotización no coincide con lo pedido, no se avanza.
- **Sin archivos de más:** controles y faltantes se informan en el chat.
- **Nada sensible en el repo:** ni costos reales, ni nombres de fábricas, ni datos de clientes.

## A definir (cuestionario pendiente)

1. **¿Hay una planilla de costeo que ya usen?** Si existe, se sigue tal cual.
2. **¿Qué gastos entran entre el FOB y la obra?** Flete internacional, seguro, derechos, tasa de estadística, despachante, puerto y terminal, flete a obra, costos bancarios. ¿De dónde sale cada valor?
3. **IVA y percepciones de importación:** ¿son costo o crédito que se recupera?
4. ~~Prorrateo de los gastos comunes~~ **Definido (18/12/2026):** por costo (valor FOB), no por volumen.
5. **Opciones de la fábrica:** ¿se costean todas?
6. **CBM faltante:** ¿se estima y se marca, o se frena y se pide a la fábrica?
7. **Moneda del costo:** ¿USD, ARS o las dos? ¿Qué tipo de cambio se usa?
8. ~~Archivo de salida~~ **Definido (18/12/2026):** `costeo.html` y `costo.json`; lo demás, en el chat.
9. ~~Tolerancia en medidas~~ **Definido (18/12/2026):** una diferencia de medida es advertencia, no frena el paso 0.

## Qué se puede reusar

En la skill actual `cotizaciones-tecnobuild`, el camino B ya pasa la cotización de la fábrica a un Excel. Sirven como punto de partida:

- `scripts/leer_proveedor.py` y `references/proveedor-esquema.md`: leen el documento y lo pasan a una estructura.
- `scripts/armar_excel.py`.
- `references/glosario.md`: términos en inglés de las fábricas.

## Para convertirla en skill

Copiar `plantillas/nueva-skill/SKILL.md` en esta carpeta y completarlo. Después, subir la versión del plugin en `plugin.json` y en `.claude-plugin/marketplace.json`, y anotar el cambio en los dos `CHANGELOG.md`.

## Prototipo de la planilla (v4, 18/12/2026)

`prototipo/costeo-v4.html`: página de costeo de origen a DDP que se abre en el navegador, sin instalar nada. Carga flete y seguro, gastos en origen y destino, percepciones, tipo de cambio y productos con su NCM, y calcula el landed neto por producto, por unidad, por m² y en pesos. Incluye un escenario de subfacturación que muestra la recaudación que pierde el Estado y la ventaja de costo del infractor frente al que cumple.

- Trae solo un caso hipotético: no hay costos reales (regla 4 de `CONTRIBUIR.md`).
- Los cambios se guardan en el navegador. «Descargar datos» baja un JSON para que Claude siga desde ahí.
- El cálculo dice replicar `calcular()` de `scripts/armar_costeo.py`, que todavía no está en el repo.
