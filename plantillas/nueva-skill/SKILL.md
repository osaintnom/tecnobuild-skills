---
name: nombre-en-minusculas-con-guiones
description: Qué hace esta skill y CUÁNDO usarla, con las frases que diría alguien del equipo ("armá la cotización", "pasame la plantilla"). Claude decide si la usa leyendo solo esta línea, así que tiene que ser concreta.
---

# Nombre del proceso

Una o dos frases: para qué sirve y qué entrega.

Antes de empezar, usá la skill `contexto-tecnobuild` para la voz, la marca y lo que no se puede afirmar.

## Qué necesito

- Lo que tiene que traer la persona (archivo, datos, etc.).

## Paso a paso

Cada paso hace una sola cosa y se escribe con la misma receta. Si un paso no entra en la receta, dividilo en dos.

- **Las cuentas, los prorrateos y el formato van en un script.** Tienen que dar siempre igual.
- **Leer documentos desprolijos, traducir, preguntar y decidir lo hace Claude.**
- **El primer paso es siempre el cuestionario.** Sin respuestas, no se sigue.

### 1. Cuestionario

- **Entrada:** lo que trajo la persona.
- **Qué hace:** pregunta lo básico. Lo que se detecta en los archivos se muestra como opción, nunca se da por hecho.
- **Quién:** Claude.
- **Salida:** las respuestas, guardadas en el archivo de trabajo.
- **Control:** están todas las respuestas obligatorias.
- **Cuándo frenar:** falta una respuesta o es ambigua → repreguntar.

### 2. Nombre del paso

- **Entrada:** qué recibe y de dónde (archivo del paso anterior, dato de la persona).
- **Qué hace:** una sola cosa.
- **Quién:** script (`scripts/...`) o Claude.
- **Salida:** qué archivo deja y con qué nombre.
- **Control:** cómo se sabe que salió bien (los totales cierran, no cambió ningún número, el archivo abre).
- **Cuándo frenar:** qué falta o qué está mal para no seguir, y qué se le pregunta a la persona.

## Reglas

- Lo que nunca se hace y lo que siempre se revisa.

## Al terminar

- Qué se entrega y qué dudas se le muestran a la persona.

<!--
Archivos opcionales al lado de este:
  references/  textos largos que Claude lee solo cuando los necesita
  assets/      plantillas, logos, archivos que se copian
  scripts/     código que Claude corre
-->
