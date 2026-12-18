# costo-a-cliente · Etapa 3: cotización al cliente

> **En armado.** Esta carpeta todavía no es una skill: no tiene `SKILL.md`, así que Claude no la carga. Este archivo junta lo que definimos hasta ahora (16/12/2026) para que cualquiera pueda seguir trabajando.

## Dónde encaja

El circuito de cotización tiene tres etapas:

| # | Etapa | Skill | Estado |
|---|---|---|---|
| 1 | Pedido a la fábrica | `cliente-a-proveedor` | ✅ hecha |
| 2 | Costo puesto en obra | `proveedor-a-costo` | 🚧 en armado |
| 3 | **Cotización al cliente** | **`costo-a-cliente`** | 🚧 en armado |

Ya no hay una etapa de relevamiento aparte. Cada etapa pregunta en su propio cuestionario lo que necesita. A esta le toca preguntar el cliente, la obra, el contacto y la forma de pago que pretende.

```mermaid
flowchart LR
    A[/"Costo puesto en obra por producto<br/>sale de proveedor-a-costo"/] --> E["costo-a-cliente"]
    B[/"Ganancia · esquema de pagos<br/>financiación · planos del cliente<br/>cliente, obra y contacto"/] --> E
    E --> C[/"PDF para el cliente<br/>con la marca"/]
```

## Qué hace

Sobre el costo de la etapa 2, suma la **ganancia** y arma la **financiación**. Con eso sale el **PDF de la cotización para el cliente**.

**Reemplaza a `cotizaciones-tecnobuild`.** Esa skill sigue funcionando mientras tanto. Cuando esta esté lista, se retira.

## Entradas

- **Costo por producto:** `OP-XXXX costo.json`, el que sale de `proveedor-a-costo` (formato en su README).
- **Ganancia:** la define el usuario en cada operación. Nunca se sube al repo.
- **Esquema de pagos y financiación.**
- **Planos del cliente**, para las miniaturas de cada ítem.
- **Cliente, obra y contacto.** Son datos que antes cubría el relevamiento.

## Salidas

Solo se generan archivos para lo que se entrega. Los controles y faltantes van al chat.

- **`OP-XXXX cotización.pdf`:** el PDF para el cliente, con la marca de TECNO.BUILD.

## Pasos (propuesta, 18/12/2026)

Cada paso sigue la receta de `plantillas/nueva-skill/SKILL.md`.

| Paso | Qué hace | Entrada | Salida |
|---|---|---|---|
| 1 Cuestionario | Pregunta los datos del cliente y de la propuesta. | `costo.json` | En el chat: cliente, obra, contacto, opciones a ofrecer, validez |
| 2 Ganancia | Aplica el margen sobre el costo. | `costo.json` + margen *(a definir)* | Precio de venta por producto |
| 3 Financiación | Arma el esquema de pagos y el canje por m². | Precios + esquema *(a definir)* | Cuotas, fechas y m² de canje |
| 4 Armar PDF | Cotización con la marca y los planos. | Precios + financiación + planos del cliente | `OP-XXXX cotización.pdf` |
| 5 Revisar | Controla que no haya nada de la fábrica y que no falte nada. | `cotización.pdf` | En el chat: OK o faltantes |

## Financiación (idea a confirmar)

- **Pagos:** se habló de un esquema 30 / 20 / 50. Faltan definir los hitos de cada pago. Hoy la skill actual dice anticipo del 50 % para confirmar.
- **Canje del 50 % final por m² de obra:**

  `m² = S × (1 + r)^(t/12) × (1 + k) / P`

  Falta definir y validar cada variable antes de usarla: saldo `S`, tasa anual `r`, plazo en meses `t`, prima `k` y precio del m² `P`.

## Reglas que ya existen (vienen de `cotizaciones-tecnobuild`)

- Nunca mostrar al cliente el nombre del fabricante, sus datos, sus códigos ni su costo.
- No inventar precios.
- Las condiciones por defecto están en `cotizaciones-tecnobuild/references/reglas.md`: plazo de 120 días por etapas, AMBA puesto en obra, validez de 20 días, flete a obra incluido y sin instalación. **Hay que revisarlas.** El plazo de la fábrica del caso real (unos 45 días desde el pago) no coincide con los 30 días de producción que figuran ahí.

## A definir

1. **Hitos del 30 / 20 / 50:** ¿cuándo se paga cada parte?
2. **Cómo se aplica la ganancia:** ¿un porcentaje sobre el costo, por producto, por rubro u otro criterio?
3. **Canje por m²:** ¿de dónde sale cada variable de la fórmula y quién la aprueba?
4. **Cambios entre lo pedido y lo cotizado:** ¿se le muestran al cliente los desvíos de la fábrica? ¿Cómo?
5. **Opciones:** si la fábrica cotizó dos variantes, ¿se ofrecen las dos al cliente?
6. **Plazos:** ¿cómo se le muestran al cliente las etapas y los días?
7. **Archivos de salida:** ¿solo el PDF? Hoy `cotizaciones-tecnobuild` también genera HTML para Figma y una lista de faltantes.

## Qué se puede reusar

De `cotizaciones-tecnobuild` (camino C, Excel → PDF):

- `scripts/plantilla_html.py`, `scripts/cotizar.py`, `scripts/planos.py` y `assets/estilos.css`: el diseño del PDF con la marca.
- `references/reglas.md`: la estructura del PDF (portada y una página por opción).

## Para convertirla en skill

Copiar `plantillas/nueva-skill/SKILL.md` en esta carpeta y completarlo. Después, subir la versión del plugin en `plugin.json` y en `.claude-plugin/marketplace.json`, y anotar el cambio en los dos `CHANGELOG.md`. Al retirar `cotizaciones-tecnobuild`, actualizar también `procesos/` y el `README.md` raíz.
