# Posición arancelaria (NCM): cómo buscarla

La NCM define cuánto se paga de derechos, estadística e IVA. Un error acá cambia todo el costeo, así que lo que busca Claude es siempre una **propuesta a confirmar con el despachante**.

## Cómo buscar

1. **Describí el producto por lo que es, no por su nombre comercial:** material, terminación, uso. Ejemplo: "baldosa de cerámica esmaltada, absorción de agua menor a 0,5 %" en lugar de "porcelanato Calacatta". Si falta un dato que cambia la posición (material, absorción, si es eléctrico), preguntalo.
2. **Buscá la posición de 8 dígitos** del Nomenclador Común del Mercosur (NCM), con su apertura argentina si la tiene.
3. **Fuentes, en este orden:**
   - ARCA (ex AFIP): Arancel Integrado Aduanero y consultas de posición.
   - Normas en el Boletín Oficial que fijen alícuotas de derechos o IVA para esa posición.
   - Sitios de consulta arancelaria reconocidos (por ejemplo, Tarifar) o guías de despachantes. Sirven como pista, no como fuente única.
4. **De la misma fuente, sacá:** % de derechos de importación extrazona (DIE), % de tasa de estadística y alícuota de IVA (21 % o 10,5 %).
5. **Anotá la URL** en `ncm_fuente` y dejá `ncm_estado: "a confirmar"`.
6. **Si hay dos posiciones posibles,** cargá la más probable y anotá la otra en el chat y en faltantes.
7. **Avisá si la posición tiene intervenciones** (certificaciones, licencias, organismos de control): puede agregar costo y tiempo.

## Si no encontrás las tasas

Pasa seguido: la búsqueda web encuentra la posición, pero no las alícuotas argentinas vigentes (prueba con aberturas de aluminio, 16/12/2026). En ese caso:

- Cargá la NCM con su fuente y dejá vacíos los % que no encontraste.
- No uses tasas de otros países, de normas viejas ni "valores habituales".
- Pedile al usuario los % (del despachante o de la consulta en ARCA). El costeo queda marcado como **incompleto** hasta tenerlos.

## Posiciones confirmadas por el despachante

Se suman acá cuando el despachante valida una posición para un producto que se repite. Solo la posición y sus porcentajes, con la fecha. Sin precios ni proveedores.

| Producto | NCM | Derechos | Estadística | IVA | Confirmada |
|---|---|---|---|---|---|
| *(vacío)* | | | | | |
