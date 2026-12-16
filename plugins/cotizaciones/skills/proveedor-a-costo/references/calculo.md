# Cómo se calcula el costeo

Mismas fórmulas en la página (`calcular()` en `assets/costeo.html`) y en el resumen del chat (`calcular()` en `scripts/armar_costeo.py`). Si cambia una, se cambian las dos.

## Por producto

| Concepto | Fórmula |
|---|---|
| FOB total | cantidad × FOB unitario |
| % FOB | FOB del producto ÷ FOB total del despacho |
| Flete prorrateado | % FOB × flete internacional |
| Seguro | FOB × % de seguro |
| **CIF (valor en aduana)** | FOB + flete prorrateado + seguro |
| Derechos | CIF × % derechos de la NCM |
| Estadística | CIF × % estadística |
| **Base del IVA** | CIF + derechos + estadística |
| IVA | base × % IVA de la NCM |
| IVA adicional | base × % IVA adicional |
| Percepción Ganancias | base × % Ganancias |
| Percepción IIBB | base × % IIBB |
| Gastos prorrateados | % FOB × (gastos de origen + gastos de destino) |
| **Landed neto** | FOB + flete + seguro + derechos + estadística + gastos (+ Ganancias e IIBB si se marcaron como costo) |
| Landed neto unitario | landed neto ÷ cantidad |
| Landed c/ IVA unitario | (landed neto + IVA + IVA adicional) ÷ cantidad |
| Landed por m² | landed neto ÷ (cantidad × m² por unidad) |

## Del despacho

- **Landed neto total:** suma de los productos.
- **Landed total c/ IVA:** landed neto + IVA + IVA adicional.
- **Desembolso total:** landed c/ IVA + las percepciones que no se sumaron al costo. Es lo que sale de caja, aunque después parte se recupere como crédito fiscal.

## En pesos

Los tributos (derechos, estadística y las percepciones que son costo) se pagan en pesos al **TC oficial**. El resto (FOB, flete, seguro, gastos) se paga con dólares comprados al **TC de pago**.

- Landed neto ARS = (landed neto − tributos) × TC de pago + tributos × TC oficial.
- Landed USD efectivo = landed neto ARS ÷ TC de pago.

## A revisar con el despachante

- Si algún gasto de origen ya está dentro del FOB o del flete (por ejemplo, el THC de origen), no se carga dos veces.
- Topes de la tasa de estadística y posiciones con alícuotas especiales.
- Base de las percepciones: el costeo usa la base del IVA.
- Prorrateo: hoy es por % de FOB para todo. Si conviene prorratear el flete por CBM (productos livianos y voluminosos), se decide y se cambia acá.
