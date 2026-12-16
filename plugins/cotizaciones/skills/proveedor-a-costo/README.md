# proveedor-a-costo · Etapa 2: costo puesto en obra

> **Primera versión de la skill (16/12/2026).** Ya tiene `SKILL.md`: costeo de varios proveedores y posiciones arancelarias en un mismo despacho, NCM buscada por Claude y página HTML que se recalcula sola. Este archivo guarda el contexto y lo que sigue pendiente.

## Dónde encaja

El circuito de cotización tiene tres etapas:

| # | Etapa | Skill | Estado |
|---|---|---|---|
| 1 | Pedido a la fábrica | `cliente-a-proveedor` | ✅ hecha |
| 2 | **Costo landeado (costo local)** | **`proveedor-a-costo`** | ✅ v1 |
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
- **Datos de nacionalización:** flete internacional y CBM (los da el forwarder), gastos del despachante, impuestos y tasas, y gastos de puerto y terminal.
- **Tipo de cambio.**
- **Zona de la obra**, para el flete hasta la obra.

## Salidas

- **Costo por producto**, por unidad y por m², con el detalle de cada componente: FOB, flete, impuestos y gastos.
- **Faltantes y dudas** para volver a la fábrica: CBM, puerto, desvíos sin marcar, validez y opciones sin rotular.
- Todo es **interno**. El costo, el nombre de la fábrica y sus códigos nunca llegan al cliente.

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
- **Nada sensible en el repo:** ni costos reales, ni nombres de fábricas, ni datos de clientes.

## Decidido (16/12/2026)

- **Estructura:** la del costeador que ya usa el equipo. Datos del despacho (flete aéreo o marítimo, seguro, gastos en origen y destino, percepciones, tipo de cambio), productos con su NCM y resumen con landed neto, landed con IVA y desembolso.
- **Varios proveedores y varias NCM en un mismo despacho.** Cada producto tiene sus propios derechos, estadística, IVA e IVA adicional.
- **NCM:** la busca Claude en internet y queda "a confirmar" hasta que la valida el despachante.
- **Un solo FOB y una sola cantidad por producto,** los de la factura comercial. No hay valores "declarados" distintos de los reales.
- **IVA:** crédito, no costo. **Percepciones de Ganancias e IIBB:** crédito por defecto, con la opción de sumarlas al costo.
- **Prorrateo:** por % de FOB.
- **Moneda:** USD, con conversión a pesos (tributos al TC oficial, el resto al TC de pago).
- **Salida:** página HTML interna que se recalcula sola (no Excel), lista de faltantes y resumen en el chat que se actualiza con cada cambio.

## A definir (siguiente versión)

1. **Base de las percepciones:** la skill usa CIF + derechos + estadística (la base del IVA). El costeador anterior usaba el CIF. Confirmar con el despachante.
2. **Prorrateo del flete:** hoy es por % de FOB. ¿Conviene por CBM cuando hay productos livianos y voluminosos en el mismo contenedor?
3. **Gastos de origen:** ¿el THC u otros ya vienen dentro del FOB o del flete? Evitar cargarlos dos veces.
4. **Costos bancarios** (transferencia al exterior): ¿se suman como gasto del despacho?
5. **Opciones de la fábrica:** si cotiza dos variantes, ¿un costeo por opción?
6. **CBM faltante:** hoy queda en faltantes y el flete no se calcula. ¿Se estima a partir de medidas y cantidades?
7. **Paso a la etapa 3:** qué datos del costeo lee `costo-a-cliente`.
