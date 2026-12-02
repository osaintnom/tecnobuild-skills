# Formato del JSON para armar_excel.py

```text
proveedor   (interno, va solo al archivo de dudas)
  nombre, referencia, fecha, base_precio (FOB/EXW/CIF…), moneda, condiciones_pago, plazo,
  total (texto como figura), total_numero (número, para controlar la suma)
opciones    lista; normalmente una: {nombre, material}. Si el proveedor cotiza alternativas, una por alternativa.
items       uno por fila del proveedor, en el mismo orden:
  opcion            1 (o el N° de opción)
  codigo_fabrica    código del proveedor (V1, A-203…) → columna interna
  nombre            tipo de producto en español, sin marca
  medidas           {ancho, alto, prof (opcional), unidad: "mm" | "cm" | "m" | "in", detalle (opcional)}
                    los números TAL CUAL vienen; el script convierte a cm
  cantidad          número
  especificaciones  lista de "Clave: valor" en español
  costo_unitario    precio unitario del proveedor tal cual (número) → columna interna
  total_proveedor   total de la fila según el proveedor (número, para control)
  imagen            archivo de imagenes-proveedor/ que corresponde a este ítem (opcional)
  codigo, ubicacion, plano   solo si el usuario los dio
cot         datos del cliente: solo si el usuario los dio (numero, cliente, obra…)
dudas       lista de textos: faltantes, inconsistencias, supuestos
```

## Ejemplo real (cotización de ventanas, recortado a 2 ítems)

```json
{
 "proveedor": {
  "nombre": "Chengdu Dingsheng Jieyang Technology Co., Ltd.",
  "referencia": "JY261104 R66",
  "fecha": "04.11.2026",
  "base_precio": "FOB Shanghai",
  "moneda": "USD",
  "condiciones_pago": "T/T o Alibaba: 30 % anticipo para iniciar producción, 70 % antes del embarque",
  "plazo": "Aprox. 45 días desde el pago",
  "total": "USD 30.644,82 (89 unidades · 491,55 m²)",
  "total_numero": 30644.82
 },
 "opciones": [
  {
   "nombre": "Aberturas de aluminio",
   "material": "Perfiles de aluminio sin ruptura de puente térmico · DVH 6+12A+6 templado incoloro."
  }
 ],
 "items": [
  {
   "codigo_fabrica": "V1",
   "nombre": "Ventana corrediza de aluminio · 2 hojas",
   "medidas": {
    "ancho": 2.0,
    "alto": 2.1,
    "unidad": "m"
   },
   "cantidad": 30,
   "especificaciones": [
    "Perfil: aluminio sin ruptura de puente térmico · espesor 1,8 mm",
    "Vidrio: DVH 6+12A+6 templado incoloro",
    "Herrajes: cierre de gancho embutido doble lado",
    "Aislación: Uw aprox. 3,8 W/(m²·K)"
   ],
   "costo_unitario": 266.7,
   "imagen": "p1-01.png",
   "total_proveedor": 8001.0
  },
  {
   "codigo_fabrica": "V2",
   "nombre": "Ventana corrediza de aluminio · 2 hojas + paño fijo inferior",
   "medidas": {
    "ancho": 2.0,
    "alto": 2.1,
    "unidad": "m"
   },
   "cantidad": 24,
   "especificaciones": [
    "Perfil: aluminio sin ruptura de puente térmico · espesor 1,8 mm",
    "Vidrio: DVH 6+12A+6 templado incoloro",
    "Herrajes: cierre de gancho embutido doble lado",
    "Aislación: Uw aprox. 3,8 W/(m²·K)"
   ],
   "costo_unitario": 266.7,
   "imagen": "p1-02.png",
   "total_proveedor": 6400.8
  }
 ],
 "dudas": [
  "Los códigos saltan: no aparecen V4, V8 ni V9. ¿Faltan en la cotización del proveedor o no existen?",
  "Espesor de perfil distinto: 1,8 mm en V1–V3 y 1,4 mm en V5–V12.",
  "V10, V11 y V12 no indican herrajes (por el dibujo parecen paños fijos).",
  "V5: el tipo de apertura sale del dibujo (ventana de abrir). Confirmar.",
  "Los dibujos del proveedor tienen rótulos en chino (固定 = fijo). Si se usan como imagen, revisarlos.",
  "Perfiles sin ruptura de puente térmico (non-thermal-break), según el encabezado de la tabla.",
  "El nombre del cliente que figura en la cotización del proveedor es interno: completá cliente y obra en Datos."
 ]
}
```
