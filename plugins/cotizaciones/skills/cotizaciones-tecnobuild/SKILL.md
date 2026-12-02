---
name: cotizaciones-tecnobuild
description: Todo el circuito de cotizaciones de TECNO.BUILD. (1) Entrega la plantilla Excel de cotización si alguien la pide o no la tiene. (2) Pasa la cotización de un proveedor o fábrica (PDF o Excel, en inglés) al Excel modelo, sin precios de venta. (3) Arma la cotización al cliente (PDF con la marca, HTML para Figma y lista de faltantes) a partir del Excel modelo y los planos. Usar cuando alguien de TECNO.BUILD diga "armá la cotización", "cotizá esto", "pasalo al Excel", "pasame la plantilla", adjunte el Excel modelo, adjunte una cotización de proveedor o pase los datos de una cotización como texto.
---

# Cotizaciones TECNO.BUILD

Una sola skill para todo el circuito:

```
Cotización del proveedor ──► Excel modelo (sin precios) ──► el equipo carga precios ──► PDF al cliente
                                     ▲
                    Plantilla vacía ─┘  (o datos pasados por mensaje)
```

Los cálculos, el diseño y los archivos los hacen los scripts. Vos elegís el camino, preparás la entrada, revisás el resultado y lo explicás.

Para la voz, la marca y lo que no se puede afirmar, seguí la skill `contexto-tecnobuild` (plugin `tecnobuild-base`). Si algo de acá la contradice, manda `contexto-tecnobuild` y avisá la diferencia.

## Dónde corren los scripts

Los comandos de abajo usan rutas relativas a la carpeta de esta skill (`scripts/...`). Antes de correrlos, anteponé la ruta completa de la carpeta de esta skill.

- **Claude Code:** los archivos se crean en la carpeta de trabajo actual (o en `--salida`). Trabajá en la carpeta de la obra o de cotizaciones del usuario, nunca dentro de la skill. Si falta un paquete de Python, corré `scripts/instalar.sh` (una sola vez por computadora) y volvé a intentar.
- **Claude.ai:** los adjuntos están en `/mnt/user-data/uploads/` y la salida va sola a `/mnt/user-data/outputs/`.

## Reglas que nunca se rompen

1. **No inventes datos.** Precio, medida, cantidad, condición o texto que no esté en el Excel, en el archivo del proveedor o que el usuario no haya dicho: no se completa. Queda vacío o "A definir" y va a la lista de faltantes o de dudas.
2. **Nunca pongas precios de venta** ni los calcules a mano. Los carga el equipo. Los totales, el redondeo y los pesos los calcula `scripts/cotizar.py`.
3. **Nunca muestres al cliente** el nombre del fabricante, sus datos, el código de fábrica ni el costo del proveedor. Van solo en las columnas grises "uso interno" y en el archivo de dudas.
4. **Si el Excel y los planos no coinciden, manda el Excel.** Avisá la diferencia; no la corrijas.
5. Escribí en español rioplatense, de vos, frases cortas. Más detalle en `references/reglas.md`.

## Elegí el camino

Mirá qué adjuntó o pidió el usuario:

| Situación | Camino |
|---|---|
| Pide la plantilla, o quiere cotizar y **no tiene el Excel modelo** | **A · Plantilla** |
| Adjunta la **cotización de un proveedor/fábrica** (PDF o Excel con formato propio) | **B · Proveedor → Excel** y **parar** |
| Adjunta el **Excel modelo** (hojas "Cotización" y "Configuración") | **C · Excel → PDF** |
| Pasa los datos **por mensaje**, sin archivos | **D · Texto → Excel → PDF** |

Si no está claro cuál es, preguntá. No adivines.

### A · Plantilla
```bash
python3 scripts/plantilla.py
```
Entrega `TECNOBUILD-cotizacion-plantilla-v2.1.xlsx` (si el archivo de la skill falta o está dañado, la crea de cero con el mismo formato). Explicá en 4 líneas cómo se completa: hoja **Cotización** de arriba hacia abajo (Datos, Opciones, Qué incluye, Ítems), precios en USD con centavos, medidas en cm, columna Plano opcional (`ARCHIVO p1`). Las columnas grises son de uso interno.

### B · Proveedor → Excel
1. **Leer:** `python3 scripts/leer_proveedor.py ARCHIVO_DEL_PROVEEDOR`. Imprime texto o celdas y extrae imágenes a `imagenes-proveedor/`. Además **mirá el archivo vos mismo**: las tablas de los PDF se desordenan al pasar a texto, y las imágenes se asignan al ítem mirándolas.
2. **Interpretar:** armá un JSON con el formato de `references/proveedor-esquema.md`:
   - Un ítem por fila de producto, en el mismo orden.
   - `nombre`: tipo de producto en español, genérico, sin marca.
   - `medidas`: números y **unidad tal cual vienen** (el script convierte a cm).
   - `especificaciones`: una línea por dato, "Clave: valor". Traducí con `references/glosario.md`; no agregues virtudes ni borres datos técnicos.
   - `codigo_fabrica`, `costo_unitario` (tal cual viene, sin convertir ni recargar) e `imagen`.
   - `proveedor`: datos internos (nombre, referencia, base de precio, condiciones, total).
   - `dudas`: todo lo raro o faltante (códigos salteados, totales que no cierran, ítems sin herrajes…).
   - No completes datos del cliente salvo que el usuario los haya dicho.
3. **Armar:** `python3 scripts/armar_excel.py datos.json` → Excel modelo + `dudas-proveedor-XXX.md`.
4. **Entregar y parar.** Entregá el Excel, las dudas y las imágenes. Resumí: cuántos ítems, base de precio del proveedor, dudas principales. Próximo paso del usuario: cargar el **precio de venta** de cada ítem (columna I), completar Datos (N°, cliente, obra, tipo de cambio), revisar y volver a pedir "armá la cotización" con ese Excel y los planos del cliente. **No armes la cotización al cliente en este paso**, aunque te lo pidan: sin precios de venta revisados no se cotiza.

### C · Excel → PDF
1. **Entrada:** el Excel (en Claude.ai suele estar en `/mnt/user-data/uploads/`) y los planos (PDF o imágenes), si hay.
2. **Generar:**
   ```bash
   python3 scripts/cotizar.py RUTA_DEL_EXCEL --planos CARPETA_DE_PLANOS
   ```
   `--planos` es opcional (por defecto busca junto al Excel y en `/mnt/user-data/uploads`). Salida: PDF, HTML para Figma y `faltantes-XXXX.md`. Código 2 = el Excel no se pudo leer: explicá el error en palabras simples. Si dice que el bloque Opciones está vacío, el usuario mandó la plantilla sin completar.
3. **Revisar antes de entregar:**
   - Mirá el PDF página por página: textos cortados, tablas que se pisan con el pie, dibujos que no correspondan.
   - Leé `faltantes-XXXX.md`; si hay errores de diagramación, avisá en qué páginas.
   - **Planos sin recorte:** proponé un recorte de la vista principal en % (`izquierda, arriba, derecha, abajo`), mostráselo y, si lo aprueba, agregalo en la columna Plano (`ARCHIVO p1 [7, 8, 47, 51]`) y volvé a generar.
4. **Entregar:** el PDF y un resumen corto: total de cada opción (USD y ARS), páginas, y faltantes, valores por defecto y avisos, en ese orden.
5. **Figma** (solo si lo pide): seguí `references/figma.md`. Si `scripts/subir_figma.py` devuelve código 3 (sin acceso a `mcp.figma.com`, típico de Claude.ai), no reintentes: entregá el HTML y avisá que Figma se sube desde Claude Code.

### D · Texto → Excel → PDF
Armá un JSON con lo que el usuario dijo (formato en `scripts/plantilla_excel.py`), creá el Excel con
`python3 scripts/plantilla_excel.py datos.json /mnt/user-data/outputs/cotizacion-XXXX.xlsx`,
mostrale un resumen (opciones, ítems, cantidades, precios) y **pedí confirmación**. Lo que no dijo queda vacío. Con el OK, seguí el camino C.

## Archivos
- `scripts/plantilla.py` — entrega la plantilla vacía (o la crea si falta).
- `scripts/leer_proveedor.py` — texto/celdas e imágenes del archivo del proveedor.
- `scripts/armar_excel.py` — JSON del proveedor → Excel modelo + dudas (convierte medidas a cm, controla totales).
- `scripts/plantilla_excel.py` — construye el Excel modelo v2.1 desde JSON.
- `scripts/cotizar.py` — Excel → PDF + HTML + faltantes. Usa `leer_excel.py`, `plantilla_html.py` y `planos.py`.
- `scripts/subir_figma.py` — envía el HTML a Figma.
- `assets/` — marca, fuentes y logo (copias de `tecnobuild-base`: no se editan acá, se sincronizan con `herramientas/sincronizar_marca.py` del repo), estilos y plantilla v2.1.
- `scripts/instalar.sh` — instala los paquetes de Python que usan los scripts (Claude Code).
- `references/reglas.md` — contenido, cálculo y voz. `references/figma.md` — Figma.
- `references/proveedor-esquema.md` — formato del JSON del proveedor. `references/glosario.md` — inglés → español técnico.
