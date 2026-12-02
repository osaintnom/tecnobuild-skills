# Reglas de la cotización TECNO.BUILD

## Estructura (la arma el script)
- **Portada** (fondo carbón): número, fecha, categoría y obra, título, descripción, total de cada opción en USD y ARS, aclaraciones (flete, instalación, medidas), anticipo, plazo de entrega con línea de etapas, lugar y validez.
- **Una página por opción** (fondo hueso), siempre en **tabla**: plano (miniatura), producto con medidas y especificaciones, cantidad y, si los precios son por ítem, unitario y total. Con hasta 4 ítems el plano se muestra más grande. Si no entra en una página, sigue en páginas de continuación.
- **Anexo de planos** (si "Anexo de planos" = Sí y hay planos): los planos grandes, 8 por página, sin repetir.
- Una sola opción: portada + "Detalle".

## Cálculo
- Precio unitario en USD con centavos. Total de fila = unitario × cantidad.
- Subtotal = suma exacta de las filas. Total = subtotal redondeado a unidades, con la línea "Redondeo a unidades" visible.
- ARS = total redondeado × tipo de cambio, sin decimales. Sin tipo de cambio no se muestran pesos.
- "Solo total": un total por opción (columna Total USD del bloque Opciones), sin precios por fila.
- Si falta un precio, el total de esa opción queda "A definir".

## Contenido
- Medidas en centímetros. Montos con punto de miles y coma decimal (53.007,67). Fechas DD.MM.AAAA.
- Valores netos, sin IVA, salvo que la hoja Configuración diga otra cosa.
- Condiciones por defecto (hoja Configuración): anticipo 50 % para confirmar la operación; 120 días (producción 30 + aduana China 10 + flete marítimo 60 + aduana Argentina 10); AMBA, puesto en obra; validez 20 días; incluye flete a obra; no incluye instalación.
- "Qué incluye" solo si está cargado. No agregues diferenciales por tu cuenta.
- Numeración: 4 dígitos. Correcciones de una cotización enviada: misma numeración con versión v1, v2…

## Lo que no se afirma (manual de marca)
- Garantías con años, certificaciones, inspección pre-embarque, "mejor precio", equipo propio de instalación, obras o clientes como referencia.
- Si algo está a definir, se dice "A definir".

## Voz
- Español rioplatense, de vos. Frases cortas, hechos antes que adjetivos.
- En tu respuesta al usuario: primero el resultado (totales y PDF), después lo que falta.

## Errores frecuentes
| Aviso | Qué hacer |
|---|---|
| No encuentro el bloque '…' | Alguien borró un rótulo "2. OPCIONES" / "4. ÍTEMS" de la columna A. Pedir la plantilla actual. |
| Plano '…' no se encontró | El nombre en la columna Plano no coincide con ningún archivo adjunto. Pedir el archivo o corregir el nombre. |
| Diagramación: el contenido se pasa del pie | Textos muy largos (especificaciones, descripción). Sugerir acortarlos. |
| Versión de formato distinta | Es un Excel viejo. Pasar los datos a la plantilla v2.0. |
