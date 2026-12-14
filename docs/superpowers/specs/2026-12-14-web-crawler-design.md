# Extra: una web en el asistente (Web Crawler) — diseño

Fecha: 2026-12-14. Estado: aprobado por Sergi en el chat.

## Intención

Cuando un alumno ya tiene su asistente funcionando, puede hacer un punto extra: añadir a su Knowledge Base un origen de datos **Rastreador web**. Su asistente pasa a responder también con el contenido de una web. Ver una URL entre las fuentes de **su propia app** es lo que da sentido al extra.

- **Objetivo:** que el alumno rastree una web de su tema, pregunte en su app y vea la página web citada como fuente, con un enlace.
- **No es objetivo:** cambiar el recorrido principal del taller, ni añadir conectores como Confluence o SharePoint.
- **Sería un fracaso:**
  - que la app marque como «sin respaldo» las respuestas que salen de la web;
  - que el rastreo se dispare de páginas o de coste;
  - que un enlace de una fuente ejecute código, por ejemplo con `javascript:`.

## Decisiones tomadas en el chat

- **El extra termina en su app**, sobre la misma KB y con un enlace a la URL. Se descartó probarlo solo en «Probar» de la consola: la app descartaría los fragmentos web.
- **Qué web rastrean:** una de su tema.
- **Web de reserva:** la del instituto, `https://portal.edu.gva.es/iesperemaria/`.
- **Límites:**
  - como mucho 25 páginas;
  - alcance: solo el mismo dominio;
  - si la web vive en una carpeta de un dominio compartido, un filtro de inclusión.

## Lo que hay hoy

- `app/backend/taller/citations.py` solo lee `location.s3Location.uri`. Los fragmentos web traen `location.webLocation.url` y se descartan, así que `grounded` sale falso.
- `app/backend/taller/bedrock.py` repite esa lectura en los fragmentos recuperados del panel «Qué se ha enviado a Bedrock». Con fragmentos web, la fuente sale vacía.
- `app/frontend/src/chat/SourcesPanel.tsx` pinta `citation.source` como texto.
- La política IAM del alumno (`aula/policy.py`) permite `CreateDataSource`, `StartIngestionJob` y las demás acciones sobre su propia KB, porque está etiquetada como suya. Quien rastrea la web es Bedrock, no el rol del alumno. No se espera tocar la política; el ensayo lo confirma.

## Datos de la web de reserva

- **Dominio compartido.** `portal.edu.gva.es` aloja las webs de todos los centros valencianos. Con el alcance de solo el mismo dominio, el rastreador podría salir hacia otros centros. Hace falta el filtro de inclusión `https://portal\.edu\.gva\.es/iesperemaria/.*`.
- **`robots.txt`.** Tiene `Crawl-delay: 10` y permite el contenido; solo bloquea wp-admin, el login y las búsquedas. Las 25 páginas tardan unos 4 o 5 minutos en sincronizarse.
- **Idioma.** La web está en valenciano y Nova lo entiende.

## Enfoques

Solo hay uno sensato: leer la ubicación web en el backend y mostrarla como enlace. Las alternativas eran peores:

- **Solo consola:** la app seguiría rota con fragmentos web.
- **Una KB aparte para la web:** más buckets, más pasos y un cambio de `knowledge_base_id`, y pierde la gracia de mezclar sus PDF con la web.

## Diseño

### App (rama `feature/web-crawler`, con TDD)

**Backend.** Una función compartida traduce la `location` de Bedrock a la fuente que ve el alumno:

| Origen | Clave (`uri`) | Nombre (`source`) | Enlace (`url`) |
|---|---|---|---|
| S3 | el `s3://…` | lo que hay tras la última barra, como ahora | ninguno |
| Web | la URL | dominio y ruta sin el esquema, sin `/` final y sin `?…` ni `#…`; si queda vacío, el dominio | la URL, solo si es `http` o `https` |
| Otro tipo o sin ubicación | se descarta, como ahora | | |

- `parse_citations` y los fragmentos recuperados de `bedrock.py` usan esa función.
- La cita gana el campo `url`: la URL o `null`. Los fragmentos recuperados no necesitan enlace.
- El contrato HTTP de `/api/ask` añade `url` a cada cita, y `types.ts` lo refleja.

**Frontend.**
- En la ficha de la fuente, si `citation.url` existe, el nombre es un enlace con `target="_blank"` y `rel="noopener noreferrer"`. Lleva un indicador de enlace externo coherente con `DESIGN.md`.
- Sin `url`, la ficha queda igual que ahora.
- El frontend vuelve a comprobar que el esquema es `http:` o `https:` antes de enlazar (defensa en profundidad).

### Guía del alumno

- **Nuevo apartado** «Extra: añade una web a tu asistente», entre «Prueba cruzada» y «Si algo falla». Pasos, en la consola:
  1. Abrir su KB → «Agregar» origen de datos → «Rastreador web».
  2. Poner la URL de la web de su tema.
  3. Alcance: el predeterminado, el mismo host.
  4. Máximo de páginas: 25.
  5. Si la web vive en una carpeta de un dominio compartido, el filtro de inclusión.
  6. Crear → «Sincronizar». Tarda unos minutos.
  7. Preguntar algo de la web en su app y ver la fuente con su enlace.
- **Reserva:** la web del instituto, con la URL y el filtro escritos tal cual.
- **Capturas** del ensayo y una lista «Lo tienes si…».
- **«Si algo falla» gana dos entradas:**
  - La sincronización acaba con 0 documentos: la web se pinta con JavaScript, o la bloquea su `robots.txt`. Usa la reserva.
  - El rastreo coge páginas de otras webs: falta el filtro de inclusión.

### Guion del profesor

- **Agenda:** el extra, para quien acabe la prueba cruzada.
- **Notas:** el filtro de inclusión para dominios compartidos y el tiempo de sincronización.
- **Errores:** filas nuevas en la referencia.
- **Coste:** 25 páginas por alumno es poco en embeddings.
- **Limpieza:** `baja` ya borra las KB con sus orígenes de datos. El ensayo lo comprueba.

### Ensayo en AWS

Cada escritura en AWS necesita la confirmación de Sergi.

1. `alta --sesion ensayo`.
2. Con alumno01, desde la consola: crear su KB con el flujo de la guía, añadir el rastreador web con la web de reserva y el filtro, y sincronizar.
3. Comprobar en su app que la fuente web sale con el enlace.
4. Capturas para la guía.
5. `baja --sesion ensayo`, comprobando que no queda nada.

Si la política bloquea algo, se para, se diagnostica con *systematic-debugging* y se vuelve a este diseño.

### Cierre

Revisión de las tareas y de la rama, PR a `develop` y release `v1.1.0` antes del martes. Antes de la release, el escaneo de seguridad del diff y las comprobaciones de interfaz: `impeccable detect` y una captura a 1440 px de la ficha con enlace.

## Lo que queda al criterio de quien lo construya

- El nombre de la función compartida y en qué módulo vive.
- El aspecto exacto del indicador de enlace, dentro de `DESIGN.md` y el craft-floor de impeccable.
- La redacción de la guía, con el estilo y el formato de `contenido.py`.

## Resultados del ensayo (2026-12-14)

- **El rastreador web no está disponible con nuestras KB.** En la consola, «Agregar» origen de datos → «Rastreador web - Preview» sale en gris. Por API, `CreateDataSource` con `type: WEB` como alumno01 devuelve `ValidationException: WEB data source is currently only supported for knowledge bases created with an Amazon OpenSearch Serverless vector database.` No es la política IAM: AWS solo lo admite con OpenSearch Serverless, y las KB del taller usan S3 Vectors por coste.
- **Decisión de Sergi:** el extra queda para más adelante y no entra en el taller del 15 y 16 de diciembre.
- **Estado de la rama.** `feature/web-crawler` tiene las Tareas 1 y 2 hechas y revisadas: la app acepta fuentes web y las enlaza. Las Tareas 3 y 4 quedan pendientes. No se fusiona por ahora.
- **Alternativa para retomarlo.** Usar el origen «Personalizada», que sí sale disponible con S3 Vectors. Un script de rastreo en el Codespace descargaría las páginas y las ingeriría con `IngestKnowledgeBaseDocuments`, usando la URL como identificador. La app tendría que leer `customDocumentLocation`. Sin comprobar todavía.
- **Limpieza.** `baja --sesion ensayo`: 21 borrados, 0 fallos. En la cuenta solo quedan la KB de ejemplo BNTJBJU5GY y `taller-ejemplo-vectores`.
