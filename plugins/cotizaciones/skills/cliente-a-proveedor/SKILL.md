---
name: cliente-a-proveedor
description: Arma el pedido de cotización (RFQ, quotation request) de TECNO.BUILD al proveedor o fábrica en China con un template único para todos los rubros. La página 1 es fija, en inglés y chino: proyecto, ciudad, rubro, referencia, fechas, Remarks con las 8 General rules y el recuadro Specific rules en blanco. Desde la página 2 va el Anexo con los planos y planillas del cliente, traducidos fielmente al inglés. Incluye el texto del mail. No genera planilla de respuesta: cada proveedor cotiza en su propio formato. Usar cuando alguien de TECNO.BUILD diga "pedile cotización al proveedor", "armá el RFQ", "quotation request", "mandale esto a China", "traducí la planilla para el proveedor", o adjunte planos o planillas de un cliente para cotizar en fábrica.
---

# Del cliente al proveedor: pedido de cotización (RFQ) · TECNO.BUILD

Antes de empezar, usá la skill `contexto-tecnobuild` para la voz, la marca y lo que no se puede afirmar. La primera vez en una computadora: `sh scripts/instalar.sh`.

Es el camino de **ida** (cliente → proveedor). La **vuelta** (respuesta del proveedor → cotización al cliente) la hace la skill `cotizaciones-tecnobuild`, a partir de la cotización que mande el proveedor en su propio formato.

El documento es un **template único, concreto y sencillo**, para no marear al proveedor:

| Página | Contenido | ¿Cambia? |
|---|---|---|
| **1** | `[PROJECT NAME] · [CITY]`, rubro, "Request for quotation", referencia, fecha, Reply before. **Remarks**: explicación, 8 **General rules** y recuadro **Specific rules** en blanco. Todo en inglés + chino simplificado. | Solo proyecto, ciudad, rubro, referencia y fechas |
| **2 en adelante** | **Anexo A.1, A.2…**: planos (traducidos dentro del dibujo, hoja apaisada) y planillas del cliente traducidas al inglés | Depende del material de cada cliente |

## Reglas que nunca se rompen

1. **La página 1 no se toca.** La explicación de Remarks y las 8 General rules son fijas (`GENERAL_RULES` en el script). No agregues secciones (scope, condiciones, índice, carátula).
2. **El recuadro Specific rules queda en blanco.** Lo completa TECNO.BUILD a mano. La skill **nunca** escribe ahí, ni propone ni inventa contenido.
3. **Traducción fiel del anexo.** No cambies códigos, medidas, cantidades ni especificaciones. No corrijas, redondees, completes ni reordenes. Si algo parece un error (texto cortado, celda vacía), dejalo como está y preguntá.
4. **El glosario traduce; vos no improvisás.** El script traduce solo con `references/glosario.json` y controla celda por celda que los números no cambien y que subtotales y totales cierren. Si una palabra no está en el glosario, frena: proponé la traducción y, con el OK del usuario, agregala en `glosario_extra` (y al glosario, para la próxima).
5. **Al proveedor solo llegan el nombre del proyecto y la ciudad.** Nada de nombre del cliente o desarrollador, contactos, direcciones ni precios. Si un plano los muestra, tapalos con `anexo.ocultar`.
6. Con el usuario, español rioplatense, de vos, frases cortas.

## Paso 1 · Cuestionario obligatorio (siempre, antes de todo)
**No extraigas, traduzcas ni generes nada (ni un borrador) hasta tener las respuestas.** No asumas el rubro ni qué partes del material del cliente se cotizan: TECNO.BUILD no cotiza todo con todos los proveedores. Mandá el cuestionario de `references/cuestionario.md` en un solo mensaje, con lo que encontraste en el material como opciones:
1. Rubro de este pedido.
2. Qué planillas y planos entran en el anexo.
3. Proyecto y ciudad.
4. N° de operación.
5. Proveedor y contacto.
6. Reply before.
7. Datos a ocultar.

Si una respuesta es ambigua, repreguntá. Copiá las respuestas tal cual en `cuestionario` del JSON: sin eso, el script no arma nada.
Con el rubro confirmado, escribilo en inglés (`rubro`) y proponé la traducción al chino (`rubro_zh`) para que la confirme.

## Paso 2 · Extraer fiel el material del cliente (solo lo que entra según el cuestionario)
- PDF con texto: `python3 scripts/leer_pdf.py archivo.pdf --paginas 3-7` (texto por página, respetando columnas). Escaneado: miralo y transcribí celda por celda.
- **Planillas** (`anexo.planillas`): encabezados originales, filas en el mismo orden y con los mismos textos, **incluidas las filas de subtotal** y el total general. Si una planilla sigue en otra página con el mismo título, es una sola.
- **Planos** (`anexo.laminas`): PDF, página y título original. Si el plano tiene texto vectorial, el script lo traduce en el mismo lugar. Si es una imagen escaneada, el texto no se puede reemplazar: avisá al usuario.
- Mirá las páginas como imagen para confirmar que no se corrió ninguna columna.

## Paso 3 · Borrador del anexo y dudas
```bash
python3 scripts/armar_pedido.py pedido.json --solo-anexo --salida CARPETA
```
- Si hay **errores de fidelidad** (un subtotal que no cierra, una fila con celdas de más), revisá la extracción, no el dato. Si el error está en el original, no lo corrijas: avisá.
- Si hay **palabras sin traducción**, proponé la traducción y preguntá. Juntá en la misma tanda las celdas vacías o los textos cortados del original.

## Paso 4 · Armar
```bash
python3 scripts/armar_pedido.py pedido.json --salida CARPETA
```
Salida:
- `OP-XXXX RFQ.pdf`: página 1 + Anexo, en un solo PDF.
- `OP-XXXX email.txt`: mail corto en inglés.
- `OP-XXXX control.md`: controles de fidelidad y avisos (interno).

## Paso 5 · Revisar y entregar
- Mirá el PDF página por página (pasado a imagen) y leé `control.md`.
- Entregá con un resumen corto: páginas del anexo, planillas (filas, unidades, m²), controles de fidelidad y dudas.
- Recordá que el recuadro **Specific rules** lo completan ellos antes de mandar el pedido, y dónde va el PDF en el expediente: `Clientes/…/OP-XXXX/OP-XXXX pedido proveedor.pdf`.

## Paso 6 · Aprender
- Traducciones nuevas confirmadas: proponé sumarlas a `references/glosario.json`.
- Specific rules que el usuario escribió y quiera reusar: anotalas en `references/criterios-por-rubro.md` como **ayuda-memoria para ellos**. La skill no las vuelca al documento.

## Archivos
- `scripts/leer_pdf.py`: texto del PDF del cliente, página por página.
- `scripts/instalar.sh` y `requirements.txt`: dependencias (Playwright y PyMuPDF).
- `scripts/armar_pedido.py`: página 1 fija, traducción fiel con controles, planos traducidos en el lugar, mail y control.
- `references/esquema.md`: formato del JSON.
- `references/glosario.json`: glosario fijo español → inglés. Se amplía con cada pedido.
- `references/criterios-por-rubro.md`: ayuda-memoria de qué conviene aclarar por rubro, para cuando ellos escriben las Specific rules.
- `assets/`: marca, fuentes y logo, sincronizados desde `tecnobuild-base` con `herramientas/sincronizar_marca.py`. La fuente china (WenQuanYi, recortada, con excepción de embebido) es propia de esta skill.
