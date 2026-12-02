# Cotizaciones con Claude · TECNO.BUILD

Una sola skill, **cotizaciones-tecnobuild** (plugin `cotizaciones` del repo), hace todo el circuito: te da la plantilla, pasa la cotización de la fábrica al Excel y arma el PDF para el cliente.

## Instalar (una sola vez)

**Claude Code (recomendado):** con el repo ya agregado (ver el README del repo), escribí:

```
/plugin install cotizaciones@tecnobuild
```

La primera vez que armes un PDF, Claude puede pedirte instalar unos paquetes de Python (`scripts/instalar.sh`). En una Mac con Google Chrome no hace falta: funciona sin instalar nada.

**claude.ai:** pedile a Olivier el zip de esta versión y subilo en **Configuración → Capacidades → Skills**, con **"Ejecución de código y creación de archivos"** activado.

## Probar que quedó bien
Conversación nueva → escribí **"pasame la plantilla de cotización"**. Tiene que devolverte un Excel.

## Hacer una cotización

**Si no tenés nada todavía**
Chat nuevo → **"pasame la plantilla de cotización"**. Completá la hoja **Cotización** de arriba hacia abajo: Datos, Opciones, Qué incluye (opcional), Ítems.
- Precios en USD con centavos. Si no tenés uno, dejalo vacío: sale "A definir".
- Medidas en centímetros.
- Plano (opcional): nombre del archivo y página, ej. `COCINAS-A p1`.

**Si tenés la cotización de la fábrica**
1. Chat nuevo → adjuntá el PDF o Excel del proveedor → **"pasalo al Excel"**.
2. Claude te devuelve el Excel con productos, medidas (en cm) y especificaciones en español, y una lista de dudas. **No pone precios de venta.**
3. Cargá el precio de venta de cada ítem, completá Datos (N°, cliente, obra, tipo de cambio) y revisá las dudas.

**Con el Excel completo**
Chat nuevo → adjuntá el Excel y los planos del cliente (PDF) → **"armá la cotización"**.

**Si te pasaron los datos por mensaje**
Chat nuevo → pegá el mensaje → **"armá la cotización con esto"**. Claude arma el Excel, te lo muestra para confirmar y después hace el PDF.

## Siempre
- Revisá la **lista de faltantes** antes de mandar el PDF.
- Correcciones de una cotización enviada: mismo N° con versión v1, v2…
- En Drive guardá solo el PDF final aceptado.
- La versión editable en Figma se sube desde Claude Code (pedísela al responsable).

## Si algo no funciona
- "El bloque Opciones está vacío": mandaste la plantilla sin completar.
- "No encuentro el bloque…": se borró un rótulo de la hoja. Empezá de nuevo desde la plantilla.
- "Plano no encontrado": el nombre en la columna Plano no coincide con el archivo adjunto.
- Otra duda, o algo que aprendiste y conviene sumar: ver `CONTRIBUIR.md` del repo.
