# Cómo sumar lo que sabés

El repo crece con lo que aprende cada uno. No hace falta saber git.

## Qué vale la pena sumar

- Una **corrección**: algo de acá está mal o quedó viejo.
- Una **decisión**: «desde ahora las cotizaciones llevan X», «a este tipo de cliente le respondemos Y».
- Un **aprendizaje**: «con fábricas de barandas conviene pedir muestras del anclaje antes».
- Un **proceso nuevo**: algo que hacés seguido y siempre igual.

## Cómo

**Sin git (lo normal):** en Claude Code, con el plugin instalado, decile por ejemplo:

> «Aprendí que con las mamparas hay que confirmar el espesor del vidrio antes de cotizar. Sumalo al repo de TECNO.BUILD.»

Claude busca dónde va, redacta el cambio, te lo muestra y lo manda como propuesta. *(Hasta que exista la skill `aportar`, mandale el texto a quien mantiene el repo.)*

**Con git:** rama nueva → cambio → pull request contra `main`.

## Reglas

1. **Una fuente de verdad.** Cada dato vive en un solo lugar. Si ya existe, se corrige ahí; no se copia.
2. **Hechos, no suposiciones.** Si no está confirmado, va como «A definir» o en «Pendientes».
3. **Con fecha.** Las decisiones llevan la fecha (dd/mm/aaaa) en que se tomaron.
4. **Nada sensible.** Nunca subir costos, precios de venta, márgenes, datos de clientes, contraseñas ni claves. Los nombres de proveedores solo en archivos internos, nunca en lo que genera piezas para clientes.
5. **Todo cambio se revisa** antes de llegar a todos.

## Quién revisa

Revisor: *(a definir)*. Revisa que el cambio sea correcto, que no contradiga otra skill y que no tenga datos sensibles.

## Skill nueva

Copiá `plantillas/nueva-skill/` dentro del plugin que corresponda, completá el `SKILL.md` (cada paso con la receta de la plantilla: entrada, qué hace, quién, salida, control y cuándo frenar), sumá el plugin a `.claude-plugin/marketplace.json` si es nuevo, y anotalo en `CHANGELOG.md`. Subí la versión del plugin en su `plugin.json` y en el marketplace.
