# Formato del JSON para armar_pedido.py

```text
cuestionario     OBLIGATORIO. Respuestas del usuario, tal cual, en español:
                 {rubro, incluye, proyecto, ciudad, op, proveedor, responder_antes, ocultar}
                 (ver references/cuestionario.md). Sin esto el script no arma nada.
op               "OP-0021" (obligatorio; clave del expediente)
proyecto         nombre del proyecto (obligatorio). Título de la página 1: PROYECTO · CIUDAD
ciudad           ciudad de la obra (obligatorio)
rubro            rubro en inglés (obligatorio), ej. "Aluminium windows, doors and curtain wall"
rubro_zh         rubro en chino simplificado (confirmado con el usuario)
fecha            "AAAA-MM-DD" (por defecto hoy)
responder_antes  "AAAA-MM-DD" (por defecto fecha + 7 días)
proveedor        {nombre, contacto}: solo para el saludo del mail
glosario_extra   {"palabra original": "traducción"}: solo con OK del usuario
anexo
  laminas        [{pdf, pagina, titulo}]: planos del original; sus textos se traducen en el mismo lugar
  ocultar        [textos]: se tapan en los planos sin reemplazo (datos del cliente, carteles)
  planillas      lista, en el orden del original:
    titulo       título ORIGINAL ("PLANILLA DE VENTANAS"); el script lo traduce
    columnas     encabezados ORIGINALES, en orden
    filas        cada fila = lista de celdas con el texto ORIGINAL, en el mismo orden;
                 las filas de subtotal: {"subtotal": [celdas, alineadas con las columnas]}
    total        fila de total general original (opcional), alineada con las columnas
    nota         aclaración en inglés bajo el título de la planilla (opcional)
```

No hay campos para el recuadro **Specific rules**: queda en blanco a propósito.

Numeración del anexo: primero los planos (A.1, A.2…) y después las planillas, en el orden en que aparecen.

El script reconoce la columna de cantidad (`U`, `U.`, `Cantidad` → Qty) y la de área (`Area`, `Área`) para controlar subtotales y totales.

