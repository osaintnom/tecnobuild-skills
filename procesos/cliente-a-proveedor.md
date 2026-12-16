# Pedido de cotización a la fábrica · TECNO.BUILD

La skill **cliente-a-proveedor** (plugin `cotizaciones`) arma el pedido de cotización (RFQ) para la fábrica en China, a partir de los planos y planillas que manda el cliente. Es la **ida** del circuito; la **vuelta** (cotización de la fábrica → cotización al cliente) la hace `cotizaciones-tecnobuild`.

## Instalar (una sola vez)

Viene con el plugin de cotizaciones:

```
/plugin install cotizaciones@tecnobuild
```

La primera vez, Claude puede pedirte instalar unos paquetes de Python (`scripts/instalar.sh`).

## Hacer un pedido

1. Chat nuevo → adjuntá los planos o planillas del cliente → **"armá el pedido de cotización para la fábrica"**.
2. Claude te manda un **cuestionario**. Respondelo: rubro, qué planillas y planos van, proyecto y ciudad, N° de OP, proveedor, fecha límite y si hay algo que ocultar. Sin eso no arma nada.
3. Si hay palabras que el glosario no conoce o datos raros en el original (un texto cortado, una celda vacía), te pregunta. No corrige nada del cliente.
4. Te entrega el **PDF del pedido** y el **texto del mail**.

## Qué tiene el PDF

- **Página 1 (fija, inglés y chino):** proyecto y ciudad, rubro, referencia, fecha, fecha límite y los **Remarks**: las 8 reglas generales y el recuadro **Specific rules**, que queda en blanco.
- **Página 2 en adelante:** el **Anexo** con los planos (traducidos dentro del dibujo) y las planillas del cliente traducidas al inglés, sin cambiar códigos, medidas ni cantidades.

## Antes de mandarlo

- Completá a mano el recuadro **Specific rules** con lo que la fábrica tiene que tener en cuenta en este pedido.
- Revisá que los planos no muestren datos del cliente (logos, carteles, contactos).
- Guardá el PDF en el expediente: `Clientes/…/OP-XXXX/OP-XXXX pedido proveedor.pdf`.

## Cuando responde la fábrica

Cada fábrica cotiza en su propio formato. Pasala al Excel con `cotizaciones-tecnobuild` (**"pasalo al Excel"**) y revisá que haya marcado los desvíos, el puerto y el CBM.
