# Códigos TB

El cliente siempre ve códigos propios de TECNO.BUILD, nunca los del proveedor.

## Formato

```
TB-<proveedor>-<familia>-<modelo>[-variantes]
TB-TK-PA02-050
```

- **Proveedor:** 2 letras (iniciales asignadas por TECNO.BUILD, no el nombre).
- **Familia:** 2 letras de categoría + 2 dígitos. Ej. `PA02` = segunda familia de «Pasamanos y accesorios».
- El rubro **no** va en el código.
- **Un código asignado no se cambia ni se reutiliza.**
- El código del proveedor queda solo en columnas grises internas del Excel.

## Dónde está la lista oficial

- Rubros, categorías y colores: `plugins/catalogos/skills/catalogos-tecnobuild/datos/rubros.json` del repo (iniciales de proveedores en `proveedores.json`, al lado). Detalle de cómo se arma cada código de modelo en la skill `catalogos-tecnobuild`.
- Todos los modelos: `TB-modelos-MAESTRO.xlsx` en Google Drive. Tiene columnas internas (proveedor, código de proveedor, costo y precio) que **jamás se publican**.

Una categoría nueva se agrega a la lista oficial (2 letras que no se repitan) antes de usarla.
