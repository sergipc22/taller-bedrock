# Taller de Amazon Bedrock (3 h) — diseño

Fecha: 2026-12-10 · Estado: pendiente de aprobación

## 1. Intención

Taller práctico de 3 horas sobre **Amazon Bedrock** para alumnado de FP. Se imparte dos veces con el mismo material:

- **Curso de especialización en IA y Big Data.**
- **DAW / DAM**: alumnos que el curso que viene podrían hacer IA y Big Data. Para ellos el taller también es un escaparate del curso: tienen que salir con algo que funcione, que entiendan y que les guste.

Al salir, cada alumno ha **probado y comparado modelos en Bedrock** y ha **montado su propio asistente RAG** sobre documentos que ha elegido él, en una aplicación web completa que ejecuta en su propio GitHub Codespace y adapta tocando solo la configuración. Entiende en qué consiste la app aunque no la programe: el código está a la vista.

## 2. Objetivos, no-objetivos y anti-objetivos

**Objetivos**
- Entender qué es Bedrock: catálogo de modelos, Playground, parámetros, tokens y coste.
- Entender qué es un RAG (fragmentos, embeddings, búsqueda, generación con citas) y montarlo con una Knowledge Base.
- Ver cómo se integra Bedrock en una aplicación real: qué se envía y qué vuelve.
- Que cada alumno acabe con *su* asistente (sus documentos, nombre, color, prompt, modelo) y lo pueda enseñar.

**No-objetivos**
- Programar: los alumnos no saben Python y no escriben código.
- Agentes (Bedrock Agents, AgentCore, herramientas): como mucho se mencionan al cierre como siguiente paso.
- Desplegar en AWS: nada de Lambda, API Gateway, CloudFront, CDK ni Cognito. Eso sería otro taller, que podría partir de esta misma app.
- Fine-tuning.

**Anti-objetivos** (cosas que harían fracasar el taller aunque todo funcione técnicamente)
- Que media clase se quede atascada en la instalación o en los permisos y no llegue al RAG.
- Que la app sea una caja negra: "funciona, pero no sé qué hace".
- Que un alumno pueda gastar dinero sin control en la cuenta del profesor o crear recursos fuera de lo previsto.
- Que queden recursos con coste encendidos tras la sesión, en especial OpenSearch Serverless.
- Explicaciones de nivel máster para DAW/DAM o de nivel básico para IA y Big Data.

## 3. Restricciones

- **Duración:** 3 horas por sesión, descanso incluido.
- **Fechas y tamaño:** martes 2026-12-15 (~15 alumnos) y miércoles 2026-12-16 (~35 alumnos). Diseñar para **hasta 40 alumnos a la vez**. *Supuesto del diseñador:* el martes es IA y Big Data y el miércoles DAW/DAM; solo afecta al orden del guion.
- **Plazo:** 5 días naturales desde hoy (2026-12-10). La cuenta hija y la petición de cuotas de Bedrock se hacen **el primer día**, porque una ampliación puede tardar días.
- **Cuenta de AWS:** una **cuenta hija dedicada al taller**, creada con AWS Organizations desde la cuenta del profesor (que tiene recursos de clientes y no se toca). Facturación unificada; el gasto del taller queda separado. El profesor entra con "Switch role" (`OrganizationAccountAccessRole`). Opcional: una SCP que limite la cuenta a `eu-central-1` y a los servicios del taller. Al ser una cuenta solo del taller, `baja` puede borrar todo lo que no sea un recurso permanente, y la alerta de presupuesto mide solo el taller.
- **Preparación de la cuenta nueva** (va en el guion, con días de margen): revisión de las cuotas de Bedrock (peticiones y tokens por minuto, KBs por cuenta, trabajos de ingesta simultáneos); pedir una ampliación si no dan para la clase entera a la vez.
- **Región:** `eu-central-1` (Fráncfort), ya probada con Knowledge Bases + S3 Vectors en el proyecto `~/repos/personal/chatbot_seguros`. El constructor verifica la disponibilidad de los modelos elegidos en esa región.
- **Almacén vectorial:** **S3 Vectors**. OpenSearch Serverless está prohibido por su coste base.
- **Ordenadores del aula:** solo se asume un navegador. Los alumnos **no saben Docker** y no se asume Python, Node ni permisos para instalar.
- **GitHub:** todos los alumnos tienen cuenta de GitHub. Cada uno trabaja en un **Codespace** propio, con la cuota gratuita de su cuenta (una sesión de 3 h en una máquina de 2 núcleos gasta ~6 de las 120 horas-núcleo mensuales gratuitas).
- **Idioma:** todo en **castellano**: interfaz, comentarios del `config.yaml`, materiales y mensajes de error.
- **Cuotas de la cuenta hija (`452654868747`, consultadas el 2026-12-10):** Nova Lite 400 peticiones y 400.000 tokens por minuto (se pide ampliar los tokens); `RetrieveAndGenerate` 20 por segundo; KBs por cuenta 100. **No ampliables y críticas:** 5 sincronizaciones (*ingestion jobs*) simultáneas por cuenta y `StartIngestionJob` a 0,1 por segundo (una cada 10 s). Consecuencia: la sincronización de la KB **se escalona por filas** en la guía y el guion, con documentos pequeños y una instrucción clara de qué hacer ante el error de límite. Durante el plan se evalúa si las "Managed Knowledge Bases" (200 sincronizaciones simultáneas) sirven y simplifican esto.
- **Modelos disponibles (comprobado el 2026-12-10 en la cuenta hija):** solo la familia **Amazon Nova v1** (`eu.amazon.nova-micro-v1:0`, `eu.amazon.nova-lite-v1:0`, `eu.amazon.nova-pro-v1:0`) tiene cuota por defecto; el resto (Nova 2, Mistral, Llama, OpenAI, etc.) aparece con cuota 0 en una cuenta nueva. El Playground compara **Nova Micro, Lite y Pro** (tamaño, calidad, coste). Modelo por defecto de la app: `eu.amazon.nova-lite-v1:0`. La cuenta estaba en verificación de AWS al crearla; se comprueba de nuevo antes del ensayo.
- **Tipo de Knowledge Base:** si las **Managed Knowledge Bases** están disponibles en `eu-central-1` desde la consola (se comprueba en el ensayo), se usan: sin almacén vectorial que elegir y 200 sincronizaciones simultáneas, a cambio de ~1 $ por 1.000 consultas (~5 $ por sesión de 40 alumnos). Si no, S3 Vectors con sincronización escalonada. La app es igual en ambos casos; `alta` da permisos para los dos y `baja` borra los dos.
- **Sin modelos de Anthropic (Claude):** exigen un formulario de primer uso por cuenta. El taller usa modelos de Amazon (Nova), Meta (Llama) o Mistral; las diapositivas explican que los de Anthropic existen y que para usarlos hay que rellenar ese formulario.
- **Seguridad:** las claves de IAM de los alumnos quedan en un `.env` dentro de su Codespace (no como secreto de su cuenta de GitHub, que persistiría). Se revocan al final de cada sesión.
- **Tests:** nunca llaman a AWS de verdad (dobles en memoria, con una guarda que haga fallar el test si lo intenta).

## 4. Enfoques considerados

Cómo llega a cada alumno su propia app:

| Enfoque | A favor | En contra | Decisión |
|---|---|---|---|
| **A. App compartida desplegada por el profesor**, con una configuración por alumno (`?a=alumno07`) editada desde un formulario | Nada que instalar; nada falla por los ordenadores del aula | La configuración no es un fichero de verdad; la app no es "suya"; requiere desplegar Lambda, API y frontend | Descartado como vía principal |
| **B. Cada alumno despliega su app con CDK** | URL propia, infraestructura como código real | 5-10 min por despliegue; el rol de ejecución de CloudFormation es administrador por defecto; Node/CDK en el aula; 30 min de la agenda; limpieza de 20-30 stacks | Descartado: es otro taller |
| **C. App en local con Docker** contra la Bedrock real con las claves del alumno | Fichero de configuración real; código a la vista | Los alumnos no saben Docker; si falla (WSL, demonio, permisos) no sabrán arreglarlo | Descartado |
| **D. App en local con Python vía `uv`** | Sin Docker ni Python preinstalados | Depende de la red, las políticas y el antivirus del aula | Descartado |
| **E. App en GitHub Codespaces** contra la Bedrock real con las claves del alumno | Solo navegador; entorno idéntico para todos; VS Code con todo el código y `config.yaml` real; sin infraestructura por alumno | Necesita cuenta de GitHub (la tienen); unos minutos de arranque | **Elegido** |

Plan B de la sesión: si el Codespace de un alumno falla, trabaja en pareja. No se construye la app compartida (A).

## 5. Agenda de la sesión (180 min)

Igual para los dos grupos. Lo que cambia es la profundidad (ver §5.1).

| Inicio | Bloque | Min |
|---|---|---|
| 0:00 | **Intro:** qué es un LLM, qué es Bedrock, catálogo de modelos, tokens y coste. Arranque en segundo plano: cada alumno abre su Codespace desde el repo para que esté listo al llegar a la app | 20 |
| 0:20 | **Playground:** comparar Nova Micro, Lite y Pro con la misma pregunta; temperatura; prompt del sistema. Reto guiado | 30 |
| 0:50 | **Qué es un RAG:** diagrama de fragmentos → embeddings → búsqueda → generación con citas | 15 |
| 1:05 | **Su Knowledge Base:** suben sus documentos a su carpeta de S3, crean la KB con S3 Vectors usando el rol ya creado, sincronizan y prueban en la consola | 35 |
| 1:40 | Descanso | 10 |
| 1:50 | **Su app:** en su Codespace, pegan sus claves en `.env`, arrancan la app y ponen el ID de su KB, nombre, color, prompt y preguntas de ejemplo en `config.yaml`. Experimentos guiados: 1 frente a 10 fragmentos, prompt estricto frente a laxo, pregunta fuera de tema, cambio de modelo, panel "Qué se ha enviado a Bedrock". Recorrido por `app/` para entender la arquitectura | 40 |
| 2:30 | **Prueba cruzada:** abren el asistente de un compañero (puerto del Codespace compartido como público) e intentan que se invente cosas | 20 |
| 2:50 | **Cierre:** qué hemos montado, cuánto ha costado, agentes como siguiente paso, qué se hace en IA y Big Data | 10 |

### 5.1 Diferencias por grupo
- **DAW/DAM:** intro más visual y sin matemáticas; los embeddings se explican con una analogía; el recorrido por el código se centra en la arquitectura (navegador → backend → Bedrock) y en por qué las claves no van en el navegador.
- **IA y Big Data:** intro más corta; más tiempo en los experimentos (tamaño de fragmento, puntuación de los fragmentos recuperados, comparación de modelos por coste y latencia); el recorrido por el código entra en `app.py` y en la llamada a `RetrieveAndGenerate`.

### 5.2 Planes B durante la sesión
- **KB que no se crea o no sincroniza:** el profesor tiene una **KB de ejemplo** ya creada (con documentos genéricos). El alumno pone su ID en `config.yaml` y sigue con la app.
- **Codespace que no arranca o cuota agotada:** el alumno trabaja en pareja.
- **Modelo sin acceso o con *throttling*:** `config.yaml` trae comentados dos modelos alternativos.

## 6. Qué se construye

### 6.1 La app (`app/`)

Versión reducida de la app de `chatbot_seguros`, que sirve de referencia, sin nada específico del cliente (marca, pólizas, idiomas):

- **Se conserva:** chat en React con **citas visibles** (documento y fragmento citado), estado diferenciado de **"no tengo información sobre eso"** (marcador de control al principio de la respuesta, como en seguros), preguntas de ejemplo y marca configurable (nombre, color y, opcionalmente, emoji o logo).
- **Se elimina:** panel de administración, Cognito y roles, DynamoDB, reescritura de preguntas de seguimiento, lógica multilingüe y de pólizas, Lambda, API Gateway, CDK y Docker.
- **Se añade:** panel plegable **"Qué se ha enviado a Bedrock"** en cada respuesta. Muestra la petición a `RetrieveAndGenerate` (modelo, parámetros, número de fragmentos, prompt efectivo) y la respuesta en bruto: los fragmentos recuperados, con su documento de origen y **su puntuación**, y los tokens o la latencia si están disponibles. Es lo que convierte la app en algo que se entiende sin leer código.

**Backend:** Python con FastAPI (o equivalente ligero), un solo proceso que sirve el frontend ya compilado y la API. Llama a `bedrock-agent-runtime.retrieve_and_generate` con las credenciales del `.env`. El núcleo tiene que ser corto y legible, del orden de 100-150 líneas, con comentarios en castellano pensados para que un alumno lo lea. Es material didáctico, no solo código.

**Conversación:** se usa la memoria de sesión nativa de `RetrieveAndGenerate` (`sessionId`) para las preguntas de seguimiento. Hay un botón "Nueva conversación". *Decisión del diseñador:* si `config.yaml` cambia entre dos preguntas (otro modelo, otra KB, otro prompt), la app empieza una sesión nueva y lo avisa en el chat, porque la sesión nativa queda ligada a la configuración con la que se creó (la app de referencia evitaba el `sessionId` nativo por este motivo).

**Configuración (`config.yaml`)**, comentada en castellano, campo a campo:
- `asistente`: nombre, color principal, emoji o logo, mensaje de bienvenida, preguntas de ejemplo.
- `bedrock`: `knowledge_base_id`, `modelo` (ID o perfil de inferencia, con alternativas comentadas), `temperatura`, `max_tokens`, `fragmentos` (`numberOfResults`).
- `prompt`: las instrucciones del sistema escritas por el alumno. La app añade por su cuenta los marcadores obligatorios de la plantilla (`$search_results$`, `$output_format_instructions$`) y la instrucción del marcador "sin información", para que el alumno no pueda romper el formato.

La configuración **se lee en cada petición**: se edita, se recarga el navegador y el cambio se ve sin reiniciar la app. Si el YAML no es válido o falta un campo, la app lo muestra en pantalla con un mensaje claro (fichero, línea y qué falta) en vez de caerse. Lo mismo con los errores típicos de AWS: credenciales inválidas, KB inexistente, modelo sin acceso o *throttling*.

**Diseño visual:** limpio y "de producto", que sea algo que un alumno quiera enseñar. Al ser una herramienta, el movimiento es nítido y rápido. El color del alumno tiene que funcionar con cualquier valor: el contraste del texto se calcula, como en `brand.py` de seguros.

### 6.2 Entorno del alumno: GitHub Codespaces

El repo es **público, en la cuenta personal de GitHub del profesor** (`taller-bedrock`), y cada alumno abre un Codespace sobre él con el botón "Code → Codespaces" o con un enlace directo en la guía. El Codespace se factura a la cuota gratuita del alumno, no al profesor. No hace falta que hagan fork ni push.

- **`.devcontainer/devcontainer.json`** prepara el entorno sin que el alumno haga nada: Python, dependencias del backend y frontend ya compilado. Objetivo: **del clic a la app abierta en menos de 5 minutos**. Si para lograrlo hace falta una imagen precompilada (p. ej. en GHCR) o dejar el frontend compilado en el repo, lo decide el constructor. Las *prebuilds* de Codespaces se facturan al dueño del repo, así que solo se usan si caben en la cuota del profesor.
- **Arranque de la app:** un único comando visible y documentado (p. ej. `./arrancar` o una tarea de VS Code "Arrancar asistente"). El puerto 8080 se reenvía y se abre en una pestaña nueva automáticamente.
- **Credenciales:** `.env.example` con `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` y `AWS_REGION`. El alumno lo copia a `.env` y pega sus claves de la hoja. `.env` está en `.gitignore`. Si al arrancar falta `.env` o está vacío, la app lo dice en castellano y explica cómo arreglarlo.
- **Prueba cruzada:** el alumno cambia la visibilidad del puerto a "Public" (un clic en la pestaña Puertos, explicado en la guía) y pasa la URL a su compañero. El compañero usa la app con las claves del dueño. Se acepta durante la sesión.
- **Raíz del repo** pensada para el alumno: `config.yaml` (comentado) y `README.md` breve (arrancar, editar, problemas frecuentes) a la vista al abrir el Codespace; el código en `app/`.
- **Inactividad:** Codespaces se detiene tras 30 min sin uso por defecto. La guía explica cómo reanudarlo, y el descanso no debe hacer perder nada (el `.env` y `config.yaml` persisten en el Codespace detenido).

### 6.3 Scripts del profesor (`aula/`)

Scripts idempotentes, ejecutados por el profesor con sus credenciales:

- **`alta`**: dado un número de alumnos (o una lista) y un identificador de sesión, crea:
  - un usuario IAM por alumno (`taller-<sesion>-alumnoNN`) con claves de acceso y acceso a la consola (contraseña inicial);
  - una carpeta `alumnoNN/` en un bucket de documentos compartido;
  - los permisos mínimos para el taller (ver §6.4);
  - una **hoja por alumno** (PDF o HTML imprimible) con el usuario, la contraseña, las claves, la carpeta S3, el nombre del rol de la KB y la URL de la consola, para repartir en papel.
- **`baja`**: dado el identificador de sesión, borra las KBs, las fuentes de datos, los vector buckets e índices de S3 Vectors y los documentos de los alumnos, y luego los usuarios IAM y sus claves. Primero lista lo que va a borrar y pide confirmación. Informa de lo que no ha podido borrar.
- **`ejemplo`** (`uv run python -m aula.ejemplo`): monta la **KB de ejemplo** permanente del plan B (rol propio, vector bucket e índice, documentos de ejemplo del repo bajo `ejemplo/`, KB, fuente de datos y sincronización). Se ejecuta una vez antes de la primera sesión, después de `alta`; es idempotente. La KB de ejemplo se identifica por su nombre (`taller-ejemplo`), la etiqueta `taller=permanente` y su rol propio: si ya existe una KB con ese nombre que no cumple las tres cosas, `ejemplo` aborta en lugar de adoptarla. `baja` nunca la borra.
- **Solo esos tres scripts.** No hay `comprobar`: la **comprobación previa** es una lista del guion: región, acceso a los modelos de `config.yaml`, que la KB de ejemplo responde desde un Codespace limpio, y que la alerta de presupuesto está activa.
- **Recursos permanentes** (se crean una vez y no los toca `baja`): bucket de documentos, rol de servicio de la KB, alerta de presupuesto de AWS Budgets y KB de ejemplo (con su rol, su vector bucket y sus documentos). Los crea `alta` si no existen, salvo la KB de ejemplo y lo suyo, que los crea `ejemplo`; o un paso de preparación documentado; lo decide el constructor.

### 6.4 Permisos de los alumnos

Mínimo privilegio, **todo lo que IAM permita** acotar:

- **Bedrock:** invocar modelos (Playground y app), `RetrieveAndGenerate` y `Retrieve`; crear, gestionar y sincronizar Knowledge Bases y fuentes de datos.
- **S3:** leer y escribir solo bajo su prefijo `alumnoNN/` del bucket de documentos.
- **S3 Vectors:** crear y gestionar los vector buckets o índices que la consola necesita para "crear rápido" el almacén.
- **IAM:** solo `iam:PassRole` sobre el rol de servicio de la KB ya creado. **Nunca** crear roles: en la consola eligen "usar un rol existente".
- **Nada más:** sin EC2, Lambda, OpenSearch, etc. Se deniega explícitamente `aoss:*` (OpenSearch Serverless).

Donde Bedrock o S3 Vectors no permitan acotar por alumno (por etiquetas o por nombre), se acepta que un alumno pueda ver o tocar recursos de otro, y se mitiga con la convención de nombres, la hoja de instrucciones y el script `baja`. El constructor documenta qué pudo acotar y qué no.

Actualización 2026-12-14: las Knowledge Bases se aíslan por la etiqueta `propietario` y los datos de vectores quedan vedados al alumno; ver `2026-12-14-aislamiento-kb-design.md`.

**Control de gasto:** alerta de AWS Budgets al profesor y un coste estimado por sesión en el guion. Modelos por defecto baratos (Amazon Nova Lite; alternativas de Amazon, Meta o Mistral); embeddings Titan Text Embeddings V2.

### 6.5 Materiales (`materiales/`)

- **Guía del alumno**, paso a paso y con capturas, en **formato Berlín** (skill `practicas-formato-berlin`, .docx + PDF). Cubre: abrir el Codespace, Playground (con el reto), crear la KB, configurar la app, experimentos guiados y prueba cruzada. Con una casilla "¿lo tienes?" al final de cada bloque.
- **Diapositivas** en **formato Berlín** (skill `diapositivas-formato-berlin`, .pptx): intro a LLMs y Bedrock, coste, qué es un RAG (diagrama), arquitectura de la app (navegador → backend en el Codespace → Bedrock y por qué las claves no van en el navegador) y cierre con los agentes.
- **Guion del profesor** (markdown en el repo): tiempos, qué decir en cada bloque para cada grupo, preparación del día anterior (`alta`, `comprobar`), planes B y limpieza (`baja`).
- **Documentos de ejemplo** para la KB del plan B y como sugerencia para quien no traiga documentos.

## 7. Calidad

- **Backend:** tests con `botocore` Stubber o dobles en memoria. Hay una guarda que falla si un test intenta llamar a AWS.
- **Frontend:** tests de componentes (citas, estado sin información, panel de Bedrock, error de configuración).
- **E2E:** Playwright en Docker (en la CI y en local del profesor, no en el aula), como en el proyecto de referencia `tropi_arxiu`, con el backend usando un doble de Bedrock.
- **Devcontainer:** la CI comprueba que el devcontainer se construye y que la app arranca dentro (p. ej. con `devcontainers/ci`). Capturas a 390 y 1440 px.
- **Diseño:** el proyecto tiene interfaz, así que antes de tocar el diseño se ejecutan `/impeccable init` y `/impeccable document`, y se activa `/impeccable hooks on`.
- **Pruebas contra AWS durante la construcción:** el constructor usa un perfil de AWS local que apunta a la cuenta hija del taller para iterar pronto la política de IAM (alumno de prueba con `alta` → KB creada desde la consola → Playground → app → `baja`) y sacar las capturas reales de la guía. Antes de cada escritura en la cuenta, se pide confirmación al profesor, salvo que dé permiso general para esa cuenta. Nunca se usa la cuenta de gestión.
- **Ensayo real:** antes de dar el taller por terminado, el profesor (o el constructor con las credenciales del profesor y su permiso) hace un recorrido completo con un alumno de prueba: `alta` → crear la KB desde la consola con sus permisos → app en un Codespace limpio → `baja`, y comprueba que no queda nada con coste.

## 8. Prioridades por el plazo

Con solo 5 días, por orden:

1. **Imprescindible para el martes:** cuenta hija preparada (cuotas y acceso a modelos), `alta`/`baja` con la política probada contra AWS, la app (chat con citas, estado sin información, panel "Qué se ha enviado a Bedrock", errores de configuración claros), el devcontainer con arranque en menos de 5 min, la KB de ejemplo, el guion del profesor y la guía del alumno.
2. **Si da tiempo antes del martes:** diapositivas en formato Berlín, pulido visual con impeccable, tests de componentes del frontend.
3. **Después del taller** (no bloquea las sesiones): E2E con Playwright en Docker, CI del devcontainer, imagen en GHCR si el arranque ya cumple sin ella.

Los tests del backend (con dobles de Bedrock) y el ensayo real completo **no** se recortan.

## 8. Decisiones que quedan al constructor

- Framework concreto del backend y estructura interna de `app/`, mientras el núcleo siga corto y legible.
- Lenguaje de los scripts de `aula/` (Python con `boto3` por defecto).
- Modelos concretos por defecto y alternativos, según la disponibilidad en `eu-central-1` en la fecha de construcción.
- Formato de la hoja por alumno.
- Si se reutiliza código del frontend de `chatbot_seguros` o se reescribe. Si se reutiliza, sin rastro del cliente.
