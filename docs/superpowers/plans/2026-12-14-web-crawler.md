# Extra del rastreador web — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que la app del alumno acepte y enlace fuentes web de su KB (origen «Rastreador web») y que la guía y el guion lleven el extra «añade una web a tu asistente», ensayado en AWS.

**Architecture:**
- **Backend.** Una función de `taller/citations.py` traduce la `location` de Bedrock (S3 o web) a clave, nombre y enlace. La usan las citas y los fragmentos del panel. Cada cita gana `url`.
- **Frontend.** Pinta el nombre como enlace externo cuando hay `url` http o https.
- **Ensayo.** El controlador ensaya el rastreo en AWS y saca capturas.
- **Materiales.** Con ellas se escribe el apartado de la guía y del guion.

**Tech Stack:** Python 3.12, FastAPI y pytest (uv); React, TypeScript, Tailwind, lucide-react y vitest; guía con `contenido.py` → `guia.json` → `estilo.js` y `html.js` → Chrome headless.

**Spec:** `docs/superpowers/specs/2026-12-14-web-crawler-design.md`

## Global Constraints

- **Idioma y commits.**
  - Castellano en el código, los comentarios, los tests, los documentos y los commits.
  - Conventional Commits; cada commit termina con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Web de reserva:** `https://portal.edu.gva.es/iesperemaria/`, con el filtro de inclusión `https://portal\.edu\.gva\.es/iesperemaria/.*`.
- **Límites del rastreo en la guía:** máximo 25 páginas, alcance del mismo host. El filtro de inclusión, si la web vive en una carpeta de un dominio compartido.
- **Solo se enlazan URL con esquema `http` o `https`.** Se comprueba en el backend (`url` pasa a `null`) y otra vez en el frontend.
- **Fuentes S3:** se comportan exactamente como hoy (el nombre es lo que va tras la última barra, `url: null`).
- **Enlace de la ficha:** `target="_blank"` y `rel="noopener noreferrer"`.
- **AWS y secretos.**
  - Los tests no llaman a AWS.
  - Los subagentes no tocan AWS.
  - Nada de claves, contraseñas ni contenido de `aula/salida/` en commits, logs, capturas ni informes.
- **Solo escritorio:** la interfaz se revisa a 1440 px, no a 390.

## Review Focus

1. **Una `webLocation.url` con `javascript:`, `data:` o sin esquema** nunca acaba en un `href`. Tests en las Tareas 1 y 2.
2. **Una respuesta que mezcla fuentes S3 y web** conserva las dos, en orden de aparición, y `grounded` es verdadero. Test en la Tarea 1.
3. **Un fragmento web en el panel «Qué se ha enviado a Bedrock»** lleva nombre, no un texto vacío. Test en la Tarea 1.
4. **Dos citas de la misma URL** se agrupan en una, igual que las de un mismo PDF y página. Test en la Tarea 1.
5. **Una URL muy larga** no rompe la ficha a 1440 px. Se comprueba con la captura en la revisión de la Tarea 2.

---

### Task 1: Backend — fuentes web en citas y fragmentos

**Files:**
- Modify: `app/backend/taller/citations.py`
- Modify: `app/backend/taller/bedrock.py:99-103` (fragmentos recuperados)
- Test: `tests/app/test_citations.py`, `tests/app/test_bedrock.py`; `tests/app/test_api.py` si comprueba la forma exacta de una cita.

**Interfaces:**
- Produces: `taller.citations.describe_location(location: dict | None) -> tuple[str, str, str | None] | None`. Devuelve `(uri, source, url)` o `None` cuando la ubicación no es S3 ni web.
  - **S3:** `uri` = `s3Location.uri`, `source` = lo que va tras la última `/`, `url` = `None`.
  - **Web:** `uri` = `webLocation.url` (completa). `source` = host y ruta sin el esquema, sin la `/` final y sin consulta ni fragmento; sin host, la URL tal cual. `url` = la URL si el esquema es `http` o `https` y hay host; si no, `None`.
  - Sin `uri` o `webLocation.url` vacía devuelve `None`.
- Produces: cada cita de `parse_citations` lleva la clave `url` (`str | None`) además de las actuales. La agrupación sigue siendo por `(uri, page)`.

- [ ] **Step 1: Tests que fallan** en `tests/app/test_citations.py` (añade un helper `web_reference(url, text=...)` con `{"type": "WEB", "webLocation": {"url": url}}`):
  - `test_s3_citation_has_no_url`: la cita S3 de siempre tiene `url is None`.
  - `test_web_citation_source_is_host_and_path`: `https://portal.edu.gva.es/iesperemaria/secretaria/?a=1#x` da `source == "portal.edu.gva.es/iesperemaria/secretaria"`, `uri` igual a la URL completa y `url` igual a la URL completa.
  - `test_web_root_source_is_host`: `https://example.com/` da `source == "example.com"`.
  - `test_javascript_url_is_not_linked`: `javascript:alert(1)` da una cita con `url is None`. Lo mismo con `data:text/html,x` y con `example.com/sin-esquema`.
  - `test_mixed_s3_and_web_keep_order`: un bloque con referencia S3 y otro con referencia web dan dos citas en ese orden.
  - `test_same_web_url_groups_into_one_citation`: dos bloques con la misma URL dan una cita con los dos `supports`.
  - `test_unknown_location_type_is_skipped`: `{"type": "CONFLUENCE", "confluenceLocation": {"url": "https://x"}}` no da ninguna cita.
- [ ] **Step 2:** `uv run pytest tests/app/test_citations.py -q`. Esperado: FALLAN los nuevos.
- [ ] **Step 3:** Implementa `describe_location` en `citations.py` con `urllib.parse.urlsplit` y úsala en `parse_citations`.
- [ ] **Step 4: Test que falla** en `tests/app/test_bedrock.py`: `test_retrieved_web_chunk_has_host_and_path_source`. El doble de `retrieve` devuelve un resultado con `webLocation.url = "https://portal.edu.gva.es/iesperemaria/horaris"` y el fragmento del panel lleva `source == "portal.edu.gva.es/iesperemaria/horaris"`. Además, una respuesta de `retrieve_and_generate` con solo citas web da `grounded is True`.
- [ ] **Step 5:** Haz que `bedrock.py` use `describe_location` para el `source` de los fragmentos recuperados. Si devuelve `None`, `source` es `""`, como ahora. Ajusta `test_api.py` si comprueba la forma exacta de la cita.
- [ ] **Step 6:** `uv run pytest -q`. Esperado: todo en verde, sin diagnósticos nuevos de pyright en los ficheros tocados.
- [ ] **Step 7: Commit**: `feat: la app acepta fuentes web de la Knowledge Base y les da enlace`.

### Task 2: Frontend — la ficha enlaza la fuente web

**Files:**
- Modify: `app/frontend/src/types.ts` (`Citation.url: string | null`, con un comentario de una línea)
- Modify: `app/frontend/src/chat/SourcesPanel.tsx` (`Ficha`)
- Test: `app/frontend/src/chat/ChatPage.test.tsx`; un `SourcesPanel.test.tsx` nuevo si queda más claro. Añade `url: null` a los fixtures existentes.

**Interfaces:**
- Consumes: la cita del backend con `url: string | null` (Tarea 1).
- Produces: en `Ficha`, si `citation.url` es `http:` o `https:` (compruébalo con `new URL()` dentro de try/catch), `citation.source` se pinta como `<a href={url} target="_blank" rel="noopener noreferrer">` con un icono de enlace externo de lucide-react (`ExternalLink` o `ArrowUpRight`, con `aria-hidden`). Con cualquier otra cosa, texto como ahora.

- [ ] **Step 1: Tests que fallan:**
  - `test`: una cita con `url: "https://portal.edu.gva.es/iesperemaria/horaris"` muestra un enlace con nombre accesible igual al `source`, `href` igual a la URL, `target="_blank"` y `rel` que contiene `noopener` y `noreferrer`.
  - `test`: una cita con `url: null` no tiene enlace (`queryByRole("link", { name: source })` es `null`).
  - `test`: una cita con `url: "javascript:alert(1)"` no tiene enlace.
- [ ] **Step 2:** `npm test --prefix app/frontend`. Esperado: FALLAN los nuevos.
- [ ] **Step 3:** Implementa. Lee antes el craft-floor de impeccable (`reference/craft-floor.md` del skill impeccable) y `DESIGN.md`. El enlace usa los tokens existentes (subrayado con `decoration-primary-rule` y hover `decoration-primary`, como el botón «Ver pasaje completo») y conserva `break-words` para las URL largas. Sigue `emil-design-eng` para el hover: sin animación de entrada; transición corta de color o decoración, como mucho.
- [ ] **Step 4:** `npm test --prefix app/frontend` y `npm run build --prefix app/frontend`. Esperado: en verde y sin errores de tipos.
- [ ] **Step 5: Captura** a 1440 px de una ficha web con una URL larga. Usa un servidor de vite con la respuesta de `/api/ask` simulada, o el modo que permitan los tests: nada de AWS. Guárdala en el informe, no en el repo.
- [ ] **Step 6: Commit**: `feat: la ficha de una fuente web enlaza a la página`.

### Task 3: Ensayo en AWS (controlador, no subagente)

Lo hace el controlador en la sesión principal. **Cada escritura en AWS necesita la confirmación de Sergi.** Las claves y contraseñas se leen de la hoja sin mostrarlas.

- [ ] **Step 1:** `alta --sesion ensayo`, con confirmación.
- [ ] **Step 2:** Con alumno01, en la consola, crea su KB con el flujo de la guía (etiqueta `propietario` incluida) y sincroniza sus documentos.
- [ ] **Step 3:** En la KB, añade un origen «Rastreador web» con la web de reserva, máximo 25 páginas, alcance del mismo host y el filtro de inclusión. Sincroniza.
  - Anota los nombres literales de cada botón y campo en castellano.
  - Anota el tiempo de sincronización y el número de documentos.
  - Si algo se deniega, para y usa *systematic-debugging*.
- [ ] **Step 4:** Arranca la app en local apuntando a esa KB con las claves de alumno01. Haz una pregunta que solo responda la web del instituto y comprueba la ficha con el enlace.
- [ ] **Step 5: Capturas** para la guía, sin claves visibles:
  - el botón para agregar un origen;
  - la elección de «Rastreador web»;
  - la URL y el alcance;
  - el máximo de páginas y el filtro;
  - la sincronización terminada;
  - la app con la fuente web.
  Guárdalas en `materiales/capturas/consola/` y `materiales/capturas/codespace/` con la numeración siguiente a la actual.
- [ ] **Step 6:** Escribe en el diseño (`docs/superpowers/specs/2026-12-14-web-crawler-design.md`) la sección «Resultados del ensayo»: nombres literales, tiempos y cualquier sorpresa. Commit `docs: resultados del ensayo del rastreador web` junto con las capturas.
- [ ] **Step 7:** `baja --sesion ensayo`, con confirmación. Comprueba que en la cuenta solo quedan la KB de ejemplo y su bucket.

### Task 4: Guía del alumno y guion del profesor

**Files:**
- Modify: `materiales/fuentes-guia/contenido.py` y nuevas imágenes en `materiales/fuentes-guia/img/`, copiadas de las capturas de la Tarea 3, recortadas y con el prefijo `c-` para la consola y `k-` para el codespace.
- Regenerate: `materiales/guia-alumno.docx` y `.pdf`, según `materiales/fuentes-guia/README.md`.
- Modify: `materiales/guion-profesor.md`

**Interfaces:**
- Consumes: los nombres literales, los tiempos y las capturas de la sección «Resultados del ensayo» del diseño (Tarea 3). Ningún texto de botón se inventa: si no está en esa sección, el implementador lo pregunta.

- [ ] **Step 1: Apartado nuevo** `h("Extra: añade una web a tu asistente")` en `contenido.py`, entre «Prueba cruzada» y «Si algo falla». Debe incluir:
  - Una línea de para qué sirve y que es opcional.
  - Los pasos numerados, con los nombres literales del ensayo.
  - La URL de su tema, con máximo 25 páginas y el mismo host.
  - Cuándo poner el filtro de inclusión (web dentro de una carpeta de un dominio compartido) y un ejemplo.
  - La reserva, escrita tal cual: URL y filtro de las Global Constraints.
  - Que la sincronización tarda unos minutos y por qué (la web pide pausas entre páginas).
  - Una pregunta de prueba para la reserva, sacada del ensayo.
  - Las capturas.
  - Un `tienes([...])`: la web aparece como origen sincronizado y su app cita una página web con enlace.
- [ ] **Step 2: Dos entradas en «Si algo falla»:**
  - La sincronización acaba con 0 documentos: la web se pinta con JavaScript o la bloquea `robots.txt`. Usa la reserva.
  - Aparecen páginas de otras webs: falta el filtro de inclusión.
- [ ] **Step 3: Recompila** la guía según el README: `guia.json`, docx, `guia.html` y PDF. Revisa el PDF página a página para que ninguna imagen ni bloque de código quede partido.
- [ ] **Step 4: Guion:**
  - En la agenda de 2:30-2:50, el extra para quien acabe la prueba cruzada.
  - En la referencia de errores, las dos filas nuevas.
  - Una nota de coste: 25 páginas por alumno son pocos embeddings.
  - En «Baja», que los orígenes web se borran con la KB, si el ensayo lo confirmó.
- [ ] **Step 5: Commit**: `docs: extra del rastreador web en la guía y el guion`.

### Cierre (controlador)

- Revisión final de la rama (Fable), PR a `develop`, CI en verde y merge.
- Release `v1.1.0`:
  - escaneo de seguridad de develop contra main, a esfuerzo medio;
  - `impeccable detect` sobre `app/frontend/src` y sobre la app en marcha;
  - captura de la ficha web a 1440 px;
  - PR de develop a main para que lo revise Sergi;
  - tras su merge, la etiqueta y la release.
