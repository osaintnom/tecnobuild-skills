# Cuestionario obligatorio (antes de armar cualquier cosa)

Se manda **siempre**, en un solo mensaje, **antes** de extraer, traducir o generar un borrador. No se deduce ninguna respuesta del material del cliente: que una planilla traiga ventanas, puertas y barandas no significa que se coticen todas, ni a este proveedor.

Mostrá lo que detectaste en el material como **opciones**, nunca como respuesta.

1. **Rubro de este pedido.** ¿Qué producto se cotiza con este proveedor? (ej.: solo ventanas). Un pedido = un rubro, salvo que el usuario diga otra cosa.
2. **Qué entra en el anexo.** Listá las planillas y planos que encontraste (con filas y unidades) y preguntá cuáles van. Ej.: "Encontré: planilla de barandas (31 filas), frente integral (26), puerta ventana (18), ventanas (40), fachada frente, fachada contrafrente. ¿Cuáles van?"
3. **Proyecto y ciudad**, tal como deben aparecer en el título (`PROYECTO · CIUDAD`).
4. **N° de operación** (`OP-XXXX`).
5. **Proveedor y contacto** (para el mail). Si todavía no está definido, queda genérico.
6. **Reply before.** Por defecto, 7 días desde hoy.
7. **Datos a ocultar** en los planos (nombre del cliente, desarrollador, carteles), si hay.

Las respuestas se copian tal cual en `cuestionario` del JSON (en español, con las palabras del usuario). El script no arma nada sin ellas y las deja registradas en `control.md`.

Si una respuesta es ambigua (ej.: "ventanas", y la planilla tiene "puerta ventana" además de "ventanas"), repreguntá antes de seguir.
