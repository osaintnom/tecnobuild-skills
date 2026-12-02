# Catálogos de proveedores · TECNO.BUILD

Cómo pasar el catálogo de un proveedor a un catálogo propio con la marca TECNO.BUILD.

## Instalar (una sola vez)

En Claude Code, con el repo agregado (ver README):

```
/plugin install catalogos@tecnobuild
```

Necesitás una **Mac con Google Chrome**. Si Claude dice que falta un paquete, pedile que corra el instalador de la skill.

## Usar

1. Guardá el PDF del proveedor en `Catalogos/RAW/`, sin cambiarle nada.
2. Abrí Claude Code en `Catalogos/PROCESAMIENTO` y pedile: *"pasá el catálogo RAW/archivo.pdf"*.
3. Claude extrae las fotos, transcribe las tablas, propone nombres y códigos TB y arma el Excel del proveedor. Revisá la hoja **Familias** (nombres y textos) y la hoja **Imagenes** (qué fotos hay que retocar).
4. Pedile *"armá el catálogo"*. Sale el PDF en `ENTREGABLES/` y la versión para Figma.
5. Antes de mandarlo, recorré el PDF entero.

## La regla de oro

Nada del proveedor llega al cliente: ni su nombre, logo, códigos, contacto ni el nombre de los archivos.

## Más detalle

- Paso a paso completo, con comandos: `plugins/catalogos/skills/catalogos-tecnobuild/references/proceso.md`.
- Criterios (fotos, códigos, revisión) y por qué se decidieron: `plugins/catalogos/skills/catalogos-tecnobuild/references/criterios.md`.
- Categoría, color o proveedor nuevo: se suma en `datos/` de la skill (ver `CONTRIBUIR.md`).
