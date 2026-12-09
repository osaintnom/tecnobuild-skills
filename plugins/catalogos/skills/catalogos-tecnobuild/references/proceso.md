# Catálogos TECNO.BUILD · Proceso estándar (detalle)

Cómo pasar el catálogo de un proveedor a un catálogo propio con la marca TECNO.BUILD.
Hechos hasta ahora: HNOSS 2026.8 (herrajes), GRAND 2025 (bachas), TAKA 2023 (mamparas y barandas).

## La regla de oro

**Nada del proveedor llega al cliente.** Ni su nombre, ni su logo, ni sus códigos, ni sus datos de contacto, ni el nombre de los archivos.
- El cliente ve **códigos TB propios**. El código del proveedor queda solo en columnas grises del Excel.
- Las carpetas y archivos de entrega no llevan el nombre del proveedor.
- El script del catálogo **frena** si encuentra una palabra prohibida o un código del proveedor.
- No se inventan datos. Lo que falta es "A definir" y va a la hoja Dudas.

## Carpetas

Hay dos lugares:

**La skill (repo `tecnobuild-skills`)** — lo que es igual para todos y no se toca al procesar un catálogo:
```
catalogos-tecnobuild/
├─ scripts/        armar_excel.py · armar_catalogo.py · consolidar_maestro.py · recortes… · mac/
├─ datos/
│  ├─ rubros.json        rubros, categorías y colores de TECNO.BUILD (lista única)
│  └─ proveedores.json   iniciales de cada proveedor para los códigos TB
└─ assets/         colores, fuentes, logo, estilos (copia de tecnobuild-base)
```
Una categoría, color o proveedor nuevo se agrega en `datos/` **del repo** (ver CONTRIBUIR.md), así le llega a todos.

**La carpeta de trabajo `Catalogos/`** — los catálogos en proceso. En la raíz solo hay cuatro cosas:
```
Catalogos/
├─ RAW/                          PDFs de los proveedores, tal cual llegan (no se tocan)
├─ ENTREGABLES/                  SOLO los PDF terminados: TECNOBUILD-Catalogo-<tema>-<AAAA.MM>.pdf
├─ TB-modelos-MAESTRO.xlsx       TODOS los modelos de todos los proveedores (se regenera, no se edita)
└─ PROCESAMIENTO/                trabajo interno (los comandos se corren desde acá)
   ├─ _figma/
   │  └─ Catalogo-<tema>-<AAAA.MM>/   HTML + img/ + fuentes/ para subir a Figma, y faltantes.md
   └─ <PROVEEDOR-EDICION>/       ej. HNOSS-2026.8
      ├─ imagenes/
      │  ├─ 00-paginas/             cada página del PDF en PNG
      │  ├─ 01-bloques-originales/  las fotos como vinieron en el PDF
      │  ├─ 02-fotos-principales/   la foto elegida para cada familia, recortada
      │  └─ 03-editadas/            las que retocamos nosotros (mismo nombre + -tb)
      ├─ datos/
      │  ├─ transcripcion.json / modelos.tsv   lo que dice el proveedor, tal cual
      │  ├─ familias-tb.json        nombres, textos y códigos TECNO.BUILD
      │  └─ prohibidos.json         palabras que nunca pueden salir
      └─ TB-catalogo-<...>.xlsx     Excel del proveedor (lo edita el equipo)
```

Los scripts encuentran la carpeta `Catalogos/` solos si los corrés desde adentro (o definí `TB_CATALOGOS=/ruta/a/Catalogos`). En los comandos, `$SK` es la carpeta de esta skill:
```bash
cd ~/Desktop/TecnoBuild/Catalogos/PROCESAMIENTO
```

## Paso a paso

### 1 · Recibir
Guardá el PDF del proveedor en `RAW/` sin cambiarle nada. Creá la carpeta `PROVEEDOR-EDICION`.

### 2 · Extraer imágenes
Pedile a Claude: *"extraé las imágenes del catálogo RAW/archivo.pdf"*. Hace:
- Páginas a PNG en `paginas-referencia/` (para leer y consultar).
- Fotos originales en `01-bloques-originales/`, **sin recomprimir** (`$SK/scripts/mac/extraer_jpg.sh`).
- Recorte de la foto de producto en `02-fotos-principales/` (`recortar.js`).
- Nombre de cada archivo: `pNNx` = página + bloque (a arriba, b abajo). Ej. `p02a-principal.jpg`.

### 2b · Una foto por modelo (catálogos de piezas)
El catálogo es un menú: **cada modelo lleva su foto**. Si dos modelos tienen la misma foto, se muestra uno solo (el otro queda en el Excel con `Activo = No`).
```bash
osascript -l JavaScript $SK/scripts/mac/ocr.js $(ls $PWD/PROVEEDOR/imagenes/00-paginas/p*.png) > PROVEEDOR/datos/ocr-paginas.json
python3 $SK/scripts/reocr_mosaico.py PROVEEDOR          # segunda lectura por partes: encuentra códigos que el OCR no leyó
python3 $SK/scripts/recortar_modelos.py PROVEEDOR [--codigos-tsv]
python3 $SK/scripts/recortes_manuales.py PROVEEDOR       # páginas donde el recorte automático falla
python3 $SK/scripts/limpiar_textos.py PROVEEDOR
```
- **Fotos de ambiente** (escaleras, piezas sueltas sin recuadro, fotos con el código encima): el recorte automático no sirve. Se marcan a mano en `datos/recortes-manuales.json` mirando la página con regla (coordenadas sobre ancho 1300), eligiendo el recuadro **sin el rótulo**. Ahí también se eligen las **fotos de familia** (`"familias"`), una distinta por familia y que muestre ese producto.
- **Revisión obligatoria antes de entregar:** hoja de contacto con todas las fotos de modelos y todas las de familia, y recorrida del PDF página por página. Nada de fotos vacías, cortadas, con franjas blancas o repetidas entre familias.
- `00-paginas/`: cada página del PDF en PNG, renderizada con la orientación correcta.
- El OCR de macOS ubica cada código. El recortador toma la foto de esa pieza según cómo está armada la página (`datos/disposicion.json`: foto arriba, a la izquierda, abajo, kit o barra gris).
- Todo texto con letras dentro de la foto se tapa en blanco; `limpiar_textos.py` repasa y avisa si queda algo del proveedor.
- Si el PDF trae cada producto como imagen separada (como bachas), se usa esa imagen directamente.
- En el catálogo, las familias con fotos por modelo salen como **grilla de tarjetas** (foto, código, nombre, medidas). Los modelos sin foto van en una lista "Otros modelos" al final de la familia.

### 3 · Transcribir modelos
Claude lee cada tabla y la vuelca en `datos/transcripcion.json`, **tal cual dice el proveedor** (códigos, medidas en mm, materiales, colores). Todo lo raro va como `duda`: códigos repetidos, medidas que no cierran, colores que faltan.

### 4 · Nombrar con la marca TECNO.BUILD
En `datos/familias-tb.json` cada producto del proveedor pasa a una **familia TB**:
- **Nombre** genérico en español, sin marca. Ej. "6-5-4 Layers Glass Pantry Unit" → "Despensero alto con canastos de vidrio".
- **Descripción** corta: para qué mueble, qué tiene, una medida clave. Hechos, no adjetivos. Nada de garantías ni "el mejor".
- **Código TB**: `TB-` + proveedor (2 letras: TK Taka, GR Grand, HN Hnoss; en `datos/proveedores.json` de la skill) + categoría (2 letras) + número. El rubro no va en el código. `prefijar_proveedor.py` agrega las iniciales al correr `armar_excel.py`: en `familias-tb.json` se siguen escribiendo `TB-DE01` sin iniciales. Proveedor nuevo: agregarlo a `datos/proveedores.json` del repo.

Cada categoría pertenece a un **rubro**. La lista única está en `datos/rubros.json` de la skill: todos los proveedores usan las mismas categorías, así los productos del mismo rubro quedan juntos aunque vengan de proveedores distintos.

| Rubro | Categorías |
|---|---|
| Herrajes de cocina y vestidor | DE despenseros · CO columnas y laterales · PP paneles perforados · ES especieros · CB canastos bajo mesada · EQ esquineros · AL alacenas · RE cestos de residuos · PU canastos de puerta · VE vestidor |
| Bachas y grifería | BE con escurridor · BS sin escurridor · BB esquinas rectas y bajo mesada · BM hechas a mano · BR redondas · BA mesadas de acero · VA bachas de baño · LV lavadero · GC grifería de cocina · GB grifería de baño · AB accesorios de bacha |
| Mamparas y herrajes de baño | MP mamparas · HB herrajes de mampara · PV herrajes de puertas de vidrio y corredizas |
| Barandas | BV barandas de vidrio · PO postes · PA pasamanos y accesorios · CA cable · RL rellenos y aluminio · FV fachadas y aleros de vidrio · MA madera y materia prima · EC escaleras |
| Aberturas | VB batientes de PVC · VC corredizas de PVC · LC corredizas de aluminio · LA de abrir de aluminio (proyectantes y oscilobatientes) |

En catálogos de muchas piezas (bachas, mamparas, barandas) el código es más simple: `FAMILIA-NN` → `TB-GR-BE01-07` = bacha con escurridor, modelo 07 de la tabla.

**Numeración única entre proveedores.** Antes de nombrar familias nuevas:
```bash
python3 $SK/scripts/consolidar_maestro.py --siguientes
```
Muestra el próximo código libre por categoría (si HNOSS usa DE01 a DE04, el próximo despensero es DE05).

**Código de cada modelo:** `FAMILIA-MUEBLE(cm)-NIVELES-VARIANTE-COLOR` → `TB-HN-DE01-30-5N-GR` = despensero, mueble de 30 cm, 5 niveles, gris nube.
Colores: GR gris nube · BL blanco nube · GF gris grafito · CR cromado · PL nano plata · NA naranja · CC café claro · GC gris claro · GO gris oscuro · VM verde Moran · NE negro.

Si un proveedor nuevo trae una categoría o color que no está, se agrega en `datos/rubros.json` del repo y en `familias-tb.json`.

### 5 · Armar el Excel maestro
```bash
python3 $SK/scripts/armar_excel.py HNOSS-2026.8
```
Hojas:
- **Familias**: lo que ve el cliente. Acá se corrigen nombres y textos.
- **Modelos**: un código TB por modelo y color. `Activo = No` lo saca del catálogo.
- **Imagenes**: estado de cada foto.
- **Dudas**: preguntas para el proveedor.

Columnas **grises** = uso interno (código del proveedor, costo, precio). Columnas **naranja claro** = las completa el equipo. Si se vuelve a correr el script, lo que el equipo cargó en naranja claro se conserva.

### Catálogos que no son de piezas (perfiles, producto terminado)
`armar_excel.py` está hecho para tablas de piezas con foto (herrajes, bachas, barandas). Cuando el proveedor vende **perfiles** (aberturas de PVC) o **producto terminado con una tipología por serie** (aberturas de aluminio), se arma un script propio en la carpeta del proveedor (`PROVEEDOR-EDICION/armar_xx.py`), como se hizo con los pisos SPC. Ese script:
- importa de la skill `CSS_EXTRA`, `CHROME`, `e` y `preparar_imagen` (`armar_catalogo.py`), y usa la marca de `assets/`;
- arma el Excel del proveedor con las mismas reglas (grises internos, naranja claro del equipo, hojas Imagenes y Dudas) y lo conserva al volver a correr;
- dibuja el esquema de cada modelo en SVG a partir de `familias-tb.json` (no se usan dibujos del proveedor);
- corre el mismo control de marca con `prohibidos.json` y los códigos del proveedor.

**Aberturas (decidido el 09/12/2026):** una familia por serie y los modelos son las tipologías del catálogo. **De aislación térmica o acústica no se habla** (ni valores U, ni dB, ni "A definir"). Los valores de ensayo del proveedor (aire, agua, viento) quedan en una hoja gris del Excel y no salen al catálogo hasta que se decida publicarlos. Las medidas son "a medida de tu obra" o "A definir".

### 5b · Actualizar el maestro
```bash
python3 $SK/scripts/consolidar_maestro.py
```
Arma `TB-modelos-MAESTRO.xlsx` con todos los proveedores. Hojas: **Rubros** (resumen), **Resumen** (por proveedor), **Familias**, **Modelos** (con columnas Rubro y Categoría para filtrar), **Conflictos** (códigos TB repetidos: tiene que estar vacía) y **Posibles repetidos** (mismo tipo de producto con las mismas medidas en dos proveedores: elegir cuál publicar).
El maestro no se edita: los cambios van en el Excel de cada proveedor y después se regenera.

### 6 · Revisar y editar fotos
En la hoja **Imagenes** cada foto tiene un estado:

| Estado | Qué significa | Qué hacer |
|---|---|---|
| Usar | Limpia | Nada |
| Editar | Tiene frases sobreimpresas o algo del proveedor (logo, nombre, datos) | Recortarla o retocarla |
| Revisar | Duda puntual sobre la foto | Decidir. Las marcas de terceros en objetos de muestra (latas, electrodomésticos, carteras) se aceptan: no hace falta tocarlas |
| Duplicada | Misma foto que otra familia | No se usa |
| Descartar | No sirve | No se usa |

Para retocar: abrí la foto de `02-fotos-principales/`, editala con tus medios, guardala en `03-editadas/` como `p11a-tb.jpg` y escribí esa ruta en **Archivo editado** (`imagenes/03-editadas/p11a-tb.jpg`). Pasá el estado a **Editada**.
Mientras una foto esté en "Editar" sin archivo editado, el catálogo muestra "Foto en edición".

### 7 · Generar el catálogo
```bash
python3 $SK/scripts/armar_catalogo.py HNOSS-2026.8 --edicion 11.2026 --salida Catalogo-Herrajes-2026.11 --portada TB-HN-CB02
```
Sale:
- `ENTREGABLES/TECNOBUILD-Catalogo-Herrajes-2026.11.pdf` · para mandar.
- `PROCESAMIENTO/_figma/Catalogo-Herrajes-2026.11/` · `.html` + `img/` + `fuentes/` para Figma, y `faltantes.md` (fotos pendientes, avisos y dudas abiertas).

Para usar una foto ambientada en la portada: `--portada-img imagenes/02-fotos-principales/archivo.jpg`.

Catálogos con muchos productos chicos o repetidos: agregá `--compacto`. Junta dos familias de la misma categoría en una página cuando cada una tiene hasta 9 filas (en HNOSS bajó de 52 a 41 páginas). Si hay familias casi iguales (misma foto, solo cambia una medida o un material), conviene unirlas en una sola familia en `familias-tb.json` (como ES01 = p16a + p16b).

Estructura: portada (foto a toda página, logo grande; la elige `--portada`) · índice con "cómo leer el código" · una página por familia (foto, descripción, materiales, colores, tabla de modelos) · contratapa con contacto. Sin precios.

### 8 · Controlar antes de mandar
- [ ] El script terminó sin "ERROR control de marca".
- [ ] `faltantes.md` sin fotos pendientes.
- [ ] Mirar el PDF página por página: textos cortados, tablas que se pisan con el pie.
- [ ] Buscar a ojo logos en las fotos (el script no ve dentro de las imágenes).
- [ ] Dudas importantes respondidas por el proveedor, o esos modelos en `Activo = No`.

### 9 · Figma (opcional)
Igual que las cotizaciones: desde Claude Code, *"subí el catálogo a Figma"*. Un archivo de Figma por catálogo, un frame por página.

## Para un proveedor nuevo
1. PDF en `RAW/`, carpeta `PROCESAMIENTO/PROVEEDOR-EDICION`.
2. Pasos 2 a 7. Lo que cambia entre proveedores es dónde está la foto dentro de cada página (el recorte del paso 2) y el `prohibidos.json` (nombre, marca, web, mail, teléfono y dirección del proveedor).
3. Los códigos TB siguen la numeración: si ya existe `DE04`, la familia nueva de despenseros es `DE05`, aunque sea de otro proveedor.

## Requisitos
- **Mac** (el OCR, los recortes y la lectura de PDF usan herramientas de macOS: `scripts/mac/`).
- Herramientas de línea de comandos de Apple (`xcode-select --install`), para tener `python3`.
- `sh $SK/scripts/instalar.sh` una vez (Excel, PDF e imágenes).
- Google Chrome (imprime el PDF).
