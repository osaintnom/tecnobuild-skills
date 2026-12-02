# Subir la cotización a Figma

Hacelo solo si el usuario quiere la versión editable o si lo pide. Requiere las herramientas del conector de Figma (`whoami`, `create_new_file`, `create_session`, `html_to_figma`, `use_figma`) y acceso de red a `mcp.figma.com` desde el entorno de código.

## Convenciones
- **Un archivo de Figma por cliente u obra** (ej. "TECNO.BUILD · Cotizaciones · BNP"). Si el usuario pasa un link de Figma, usá ese archivo.
- **Una página de Figma por cotización**, con el nombre "Cotización 0016 · BNP" (con versión si la tiene: "Cotización 0016-v1 · BNP").
- **Frames en fila**, de izquierda a derecha, separados 80 px y nombrados: "1 · Portada", "2 · Opción 1 · {nombre}", …, "N · Anexo · Planos". Si hay una sola opción: "2 · Detalle".
- **Actualizar = reemplazar**: si la página de esa cotización ya existe, borrá sus frames y subí los nuevos en la misma página. Nunca dejes dos versiones mezcladas.

## Pasos
1. **Archivo**: si no hay link, `whoami` para obtener el plan y `create_new_file` (tipo "design"). Si el usuario tiene más de un plan, preguntá cuál.
2. `create_session` con el fileKey y una descripción corta. Usá el `sessionId` en todas las llamadas siguientes.
3. **Página**: con `use_figma` (cargá antes la guía de `figma-use`), buscá la página "Cotización XXXX · Cliente". Si existe, borrá sus frames. Si no existe, creala con `figma.createPage()`. Devolvé el id de la página.
4. `html_to_figma` con `fileKey`, `nodeId` = id de esa página y `cssSelector` = ".page". Devuelve una `submitUrl` de un solo uso.
5. Enviá el HTML generado por `cotizar.py`:
   `python3 scripts/subir_figma.py "SUBMIT_URL" RUTA_DEL_HTML`
   - Código 3 = este entorno no llega a `mcp.figma.com`. No reintentes: avisá que la versión de Figma se sube desde Claude Code (o habilitando el dominio en la configuración de red) y entregá el HTML.
6. **Ordenar**: con `use_figma`, en esa página, nombrá los frames devueltos según las convenciones y ubicalos en fila (x = i × (ancho + 80), y = 0).
7. **Verificar**: una captura (`get_screenshot` o `node.screenshot()`) de la portada y de una página de opción. Si algo no coincide con el PDF, avisá.
8. Pasale al usuario el link del archivo y aclarale que para que otra persona edite tiene que compartirlo desde Figma (el plan gratuito permite "can view" + "Duplicate" sin pagar).

## Problemas conocidos
- La herramienta puede ignorar el `nodeId` y poner los frames en la primera página: si pasa, movelos a la página correcta con `use_figma` (`pagina.appendChild(frame)`).
- Las fuentes Archivo, Inter e IBM Plex Mono están en Figma; si aparece un aviso de fuente faltante, se acepta.
