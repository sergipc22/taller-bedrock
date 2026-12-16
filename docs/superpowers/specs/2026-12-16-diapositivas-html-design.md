# Diapositivas del taller en HTML animado

## Intención
Proyectar hoy (miércoles 2026-12-16, 15:20, DAW/DAM) las diapositivas del taller como presentación HTML con la skill `presentaciones-html-berlin`, para enseñar en movimiento el recorrido del RAG y el del código del backend. El PPTX (`materiales/diapositivas.pptx`, v1.0.2) se queda como respaldo, sin cambios.

## Objetivos
- Las 26 diapositivas del PPTX actual, mismo orden y mismo texto, con el estilo Berlín de la plantilla HTML.
- Animación paso a paso, según la tabla «Qué se anima y qué no» de la skill:
  - diagramas: 11 «Las piezas de un RAG», 12 «Buscar y luego generar», 16 «Arquitectura», 17 «Una pregunta, paso a paso»;
  - código con marcas: 18 «De config.yaml a RetrieveAndGenerate», 19 «POST /api/ask: la puerta», 20 «retrieve_and_generate: la llamada», 21 «La vuelta: texto y citas».
- El resto (portada, índice, secciones, 4-8, 13, carteles «Ahora tú» 9/14/22, 24-26) sin animación.
- Funciona sin conexión abriendo un único `.html` en Chrome (F para pantalla completa).

## No objetivos
- Notas del orador (decidido por Sergi: se pierden; el guion sigue en `materiales/guion-profesor.md` y en el PPTX).
- Guardas que comparan el código proyectado con el repo (decidido por Sergi: se pierden). El código se copia literal del repo en el estado de develop hoy.
- Paquete para Aules ni GitHub Pages; versión móvil.
- Cambiar el contenido: ni textos nuevos ni diapositivas nuevas.

## Anti-objetivos
- Una diapositiva que no se entiende sin pulsar los pasos.
- Algo cargado de internet (la red del instituto puede bloquearlo).
- Código proyectado que no coincide con el del repo.

## Enfoques
- **A (elegido):** las 26 en HTML, animando solo diagramas y código. Una sola presentación; el PPTX cubre el riesgo de plazo.
- B: solo las 9 animadas en un HTML aparte. Descartado: obliga a saltar entre programas en clase.
- Convertir el PDF a HTML: descartado, no aporta animación.

## Decisiones
- Fuentes en `materiales/fuentes-diapositivas-html/` (copia de `assets/plantilla/` de la skill; `motor.js` y `berlin.css` sin tocar; lo propio en `css/propio.css` o `js/propias.js`).
- Entregable versionado: `materiales/diapositivas.html` (HTML único de `scripts/empaquetar.py`). El PDF y el zip que genera el script no se versionan.
- Autoría y portada como el PPTX: «Tu asistente con Amazon Bedrock», Sergi Pérez Castaños.
- Colores de las parejas iguales a los del PPTX.
- Revisión: `scripts/qa.py` sin avisos; capturas a 1440 px de reposo y de cada paso; solo escritorio.

## Para el implementador
Maquetación de cada diagrama (posiciones, rótulos, pasos ≤ 8 por diapositiva) y qué explica cada paso, a partir del texto y las notas del PPTX.
