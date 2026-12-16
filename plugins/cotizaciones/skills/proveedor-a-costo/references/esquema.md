# Formato de `costeo.json`

Va en la carpeta de trabajo de cada operación, nunca en este repo. Los porcentajes se escriben como número (`3` = 3 %). Los importes, en USD. Acepta `"85,50"`, `85.5` o `"1.200"` (mil doscientos). Un valor que falta va como `null` y aparece en la lista de faltantes.

```json
{
  "referencia": "OP-0026 Pisos",
  "fecha": "16/12/2026",

  "flete": { "tipo": "maritimo", "cantidad": 28, "tarifa": 95, "total": null },
  "seguro_pct": 0.5,

  "gastos_origen":  { "armado_carga": 150, "guia": 80, "thc": 120 },
  "gastos_destino": { "tca": 400, "documentos": 90, "gastos_locales": 350,
                      "honorarios_despachante": 600, "flete_interno": 500 },

  "percepciones": { "ganancias_pct": null, "iibb_pct": null,
                    "sumar_ganancias_al_costo": false, "sumar_iibb_al_costo": false },

  "tipo_cambio": { "oficial": null, "pago": null },

  "productos": [
    {
      "proveedor": "Fábrica A",
      "producto": "Porcelanato 60 × 120 rectificado",
      "sku": "P-60120",
      "ncm": "6907.21.00",
      "ncm_estado": "a confirmar",
      "ncm_fuente": "https://…",
      "cantidad": 1200,
      "unidad": "caja",
      "m2_por_unidad": 1.44,
      "fob_unit": 11.5,
      "derechos_pct": 18,
      "estadistica_pct": 3,
      "iva_pct": 21,
      "iva_adicional_pct": null
    }
  ]
}
```

| Campo | Qué es | De dónde sale |
|---|---|---|
| `flete.tipo` | `maritimo` (cantidad en m³) o `aereo` (cantidad en kg) | forwarder |
| `flete.cantidad`, `flete.tarifa` | CBM o kg, y USD por m³ o por kg | fábrica (CBM, peso) y forwarder (tarifa) |
| `flete.total` | Total del flete si el forwarder lo da cerrado. Reemplaza cantidad × tarifa | forwarder |
| `seguro_pct` | % sobre el FOB | forwarder o aseguradora |
| `gastos_origen`, `gastos_destino` | USD | forwarder y despachante |
| `percepciones` | % de Ganancias e IIBB; si se suman al costo | despachante |
| `tipo_cambio.oficial` | ARS por USD para los tributos | usuario |
| `tipo_cambio.pago` | ARS por USD al que se compran los dólares. Vacío = oficial | usuario |
| `productos[].ncm`, `ncm_fuente` | Posición de 8 dígitos y URL de donde salió | Claude (internet) |
| `productos[].ncm_estado` | `a confirmar` o `confirmada` | usuario, cuando el despachante la valida |
| `derechos_pct`, `estadistica_pct`, `iva_pct` | % de la NCM | Claude (internet), con la misma fuente |
| `iva_adicional_pct` | % de IVA adicional | despachante |
| `m2_por_unidad` | Para sacar el costo por m² (pisos, revestimientos) | fábrica |

No existen campos de FOB, cantidad o flete "declarados": el FOB y la cantidad son los de la factura comercial. Si el JSON trae `fob_declarado`, `cantidad_declarada` o `flete_declarado`, el script se niega a armar el costeo.
