# Diapositivas del taller en HTML animado — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Las 26 diapositivas del taller como un único `materiales/diapositivas.html` que se proyecta sin conexión, con diagramas (11, 12, 16, 17) y código (18-21) animados paso a paso.

**Architecture:** Copia de la plantilla de la skill `presentaciones-html-berlin` en `materiales/fuentes-diapositivas-html/`; todo el contenido va en `index.html` (una `<section>` por diapositiva). Se empaqueta con `scripts/empaquetar.py` de la skill y se copia el HTML único a `materiales/diapositivas.html`. Un verificador propio comprueba número de diapositivas y que el código proyectado coincide con el repo.

**Tech Stack:** HTML + `motor.js`/`berlin.css` de la plantilla (sin tocar), Python 3 + Playwright (Chromium ya instalado en `~/.cache/ms-playwright`) para `qa.py`.

**Spec:** `docs/superpowers/specs/2026-12-16-diapositivas-html-design.md`

## Global Constraints

- Skill: `~/.claude/skills/presentaciones-html-berlin/SKILL.md` (leerla entera antes de empezar). Plantilla: `~/.claude/skills/presentaciones-html-berlin/assets/plantilla/`. Scripts: `~/.claude/skills/presentaciones-html-berlin/scripts/{qa.py,empaquetar.py}`.
- Fuente del contenido: `materiales/fuentes-diapositivas/build.js` (texto, orden, colores de cada pareja) y `materiales/diapositivas.pdf` (cómo se ve hoy). Mismo orden y mismo texto; no se añade contenido.
- `motor.js` y `berlin.css` no se modifican; lo propio va en `css/propio.css` o `js/propias.js`.
- Nada cargado de internet. Castellano. Sin curso académico. Autor: Sergi Pérez Castaños.
- Animación solo en 11, 12, 16, 17 (diagramas) y 18, 19, 20, 21 (código con marcas). Ninguna otra diapositiva lleva `data-p`. Máximo 8 pasos por diapositiva. Las explicaciones se acumulan.
- En una misma diapositiva no juntar ocre con gold ni blue con cyan.
- Código copiado literal de `config.yaml`, `app/backend/taller/main.py` y `app/backend/taller/bedrock.py` tal como están en la rama (mismas líneas que las diapositivas 18-21 del PPTX).
- Revisión visual solo a 1440 px de ancho (escritorio); no se revisa a 390.
- No versionar el PDF ni el zip de `empaquetar.py`; sí `materiales/diapositivas.html` y `materiales/fuentes-diapositivas-html/`.
- Commits Conventional en castellano con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No tocar `materiales/guia-alumno.pdf` ni `materiales/Guia AWS Bedrock.pdf` (cambios locales de Sergi): `git add` solo de rutas concretas.

## Review Focus

- Proyector a 1280×720 o 1920×1080: nada se sale del lienzo ni del `.cuerpo` (lo cubre `qa.py`, Task 1-3).
- Abrir `materiales/diapositivas.html` con doble clic (`file://`) sin red: fuentes e iconos cargan (Task 1, paso de verificación sin red).
- Código proyectado distinto del repo por una copia a mano (Task 3: `verificar.py` lo compara línea a línea).
- Pulsar → al entrar en una diapositiva animada: debe verse entera y comprensible sin pasos (Task 2-3, capturas `hoja-N.png`).
- Botón «PDF» de la barra: descarga el PDF empaquetado de la última versión (Task 3, reempaquetar al final).

---

### Task 1: Esqueleto, diapositivas sin animación y verificador

**Files:**
- Create: `materiales/fuentes-diapositivas-html/` (copia de la plantilla), `index.html` con las 26 `<section>`; las 8 animadas aún como versión quieta provisional (contenido completo, sin `data-p`)
- Create: `materiales/fuentes-diapositivas-html/verificar.py`
- Create: `materiales/fuentes-diapositivas-html/README.md` (cómo revisar y empaquetar, 10-15 líneas)
- Create: `materiales/diapositivas.html`

**Interfaces:**
- Produces: `verificar.py <carpeta>` → sale con código 0 e imprime `OK 26 diapositivas` si hay exactamente 26 `section.d`/portada/secciones/cierre según cuente el motor, y para cada `<script class="codigo" data-archivo=...>` cuyo `data-archivo` sea `config.yaml`, `main.py` o `bedrock.py`, cada línea no vacía y que no sea comentario de omisión (`# ...`) aparece literal (sin espacios finales) en el fichero del repo correspondiente; si no, imprime `DISTINTO <archivo>: <línea>` y sale con 1.

- [ ] **Step 1:** Escribir `verificar.py` y comprobar que falla sobre la plantilla sin adaptar (no hay 26 diapositivas). Run: `python3 materiales/fuentes-diapositivas-html/verificar.py materiales/fuentes-diapositivas-html` → Expected: sale con 1.
- [ ] **Step 2:** Maquetar las 26 diapositivas con el texto de `build.js` (portada, índice, 4 secciones, carteles «Ahora tú» como tarjetas/notas, tablas nativas, cierre). Las 18-21 ya con su código (sin marcas animadas todavía).
- [ ] **Step 3:** Run `verificar.py` → `OK 26 diapositivas`, código 0.
- [ ] **Step 4:** Run `uv run -q --with playwright python ~/.claude/skills/presentaciones-html-berlin/scripts/qa.py materiales/fuentes-diapositivas-html /tmp/…/qa` → sin avisos. Mirar todas las `hoja-N.png` frente a la página N de `materiales/diapositivas.pdf`.
- [ ] **Step 5:** Empaquetar (`empaquetar.py materiales/fuentes-diapositivas-html "Tu asistente con Amazon Bedrock" <scratch>`) y copiar el `.html` único a `materiales/diapositivas.html`. Abrirlo con Chromium sin red (`--offline` o contexto con red bloqueada) y comprobar en captura que fuentes e iconos se ven.
- [ ] **Step 6:** Commit `feat: diapositivas del taller en HTML (sin animación)`.

### Task 2: Diagramas animados (11, 12, 16, 17)

**Files:**
- Modify: `materiales/fuentes-diapositivas-html/index.html` (secciones 11, 12, 16, 17), `materiales/diapositivas.html`

**Interfaces:**
- Consumes: estructura de Task 1.

- [ ] **Step 1:** Guion de análisis (en el informe): para cada una de las 4, qué nodos son fijos (sin `data-p`), qué ocurre en cada paso y su línea de `.explica`, sacado de las notas del orador de esas diapositivas en `build.js`.
  - 11: Usuario → Tu app → Bedrock [KB: Titan V2 + S3 Vectors] → Nova → respuesta, los 5 pasos numerados del PPTX.
  - 12: búsqueda (vectorizar la pregunta con Titan V2, recuperar trozos) y luego generación (prompt con trozos → modelo → respuesta con citas).
  - 16: navegador → backend en el Codespace → Bedrock, y por qué las claves no van en el navegador.
  - 17: la pregunta paso a paso, ida y vuelta.
- [ ] **Step 2:** Implementar con `.diagrama`, `data-c`, flechas `data-viaja`/`data-vuelta`, `.explica` acumulativa; colores iguales a los del PPTX.
- [ ] **Step 3:** `qa.py` sin avisos; mirar `hoja-N.png` (se entiende al entrar) y todas las `pasos-NN.png` de las 4.
- [ ] **Step 4:** Reempaquetar, copiar a `materiales/diapositivas.html`, `verificar.py` OK, commit `feat: diagramas animados del RAG y la arquitectura`.

### Task 3: Código animado (18, 19, 20, 21)

**Files:**
- Modify: `materiales/fuentes-diapositivas-html/index.html` (secciones 18-21), `materiales/diapositivas.html`

**Interfaces:**
- Consumes: `verificar.py` de Task 1.

- [ ] **Step 1:** Comprobar que `verificar.py` detecta una copia mala: cambiar temporalmente un carácter de una línea de código en la 20 → Expected `DISTINTO bedrock.py: …`, código 1; deshacer.
- [ ] **Step 2:** Marcas `data-marcas` y una `.llamada` por marca con el mismo número, color y texto que las tarjetas del PPTX (diapositivas 18-21 de `build.js`); la tira de endpoints y la nota de `/docs` de la 19 sin animar.
- [ ] **Step 3:** `qa.py` sin avisos (el código cabe entre 14 y 20 px); mirar `hoja-N.png` (todo visible atenuado) y `pasos-NN.png`.
- [ ] **Step 4:** `verificar.py` OK. Reempaquetar, copiar a `materiales/diapositivas.html`, comprobar que el botón «PDF» descarga el PDF de esta versión. Commit `feat: código del backend animado paso a paso`.
