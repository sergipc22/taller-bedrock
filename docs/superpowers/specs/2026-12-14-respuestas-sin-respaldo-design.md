# Respuestas sin respaldo: texto en castellano y marcador a mitad — diseño corto

**Por qué:** en el ensayo en Codespaces (2026-12-14) salieron dos fallos que los alumnos verán en los experimentos guiados:

1. Con una pregunta fuera de tema, el aviso «No he encontrado esto en tus documentos» sale bien, pero debajo aparece en inglés el texto fijo de Bedrock: «The model cannot find sufficient information to answer the question.». La frase la emite el servicio, no el modelo siguiendo el prompt: sale igual en la consola, con la plantilla por defecto, y en la app.
2. Con una pregunta doble y pocos fragmentos, el modelo contesta la parte que tiene respaldo y escribe `SIN_RESPALDO:` delante de la parte que no. `strip_no_info_marker` solo trata el marcador al principio, así que aparece tal cual a mitad del texto.

**Objetivo:** el alumno nunca ve el marcador interno ni la frase de Bedrock en inglés.
**No objetivos:** cambiar el prompt, el frontend o la detección de «sin respaldo», que sigue viniendo del marcador al principio o de la falta de citas.

## Enfoques

- **Elegido: limpiar en el backend.** Se traduce la frase fija de Bedrock y se quita el marcador de mitad de texto, tanto de la respuesta como de los textos de las citas (`supports`). El frontend coloca las marcas de las fuentes buscando esos textos dentro de la respuesta, así que tienen que limpiarse igual.
- Descartado: reforzar el prompt para que el modelo no mezcle. No es fiable y no resuelve la frase de Bedrock, que no depende del prompt.
- Descartado: tratarlo en el frontend. Los textos de las citas y la respuesta se preparan en el backend, que es donde ya vive `strip_no_info_marker`.

## Comportamiento

- Si la respuesta, sin espacios a los lados, coincide con `The model cannot find sufficient information to answer the question` (sin distinguir mayúsculas, con o sin punto final) y no tiene respaldo, el texto pasa a ser **«Ninguno de los fragmentos recuperados responde a la pregunta.»**.
- Si el marcador está al principio, todo sigue igual: «sin respaldo» y texto sin el marcador.
- Si el marcador aparece en otro sitio, se quita con los espacios horizontales que lo siguen y queda la explicación. La respuesta conserva sus citas y su respaldo.

## Lo que decide quien lo implemente

La expresión regular y dónde exactamente se limpian las citas, siempre que se cumplan los tests del plan.
