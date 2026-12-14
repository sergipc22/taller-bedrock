# Taller de Amazon Bedrock — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir para el martes 2026-12-15 la app de chat RAG que los alumnos ejecutan en GitHub Codespaces, los scripts `alta`/`baja` de la cuenta del taller y los materiales de la sesión.

**Architecture:** Un único proceso Python (FastAPI) sirve el frontend React compilado y una API mínima. Esa API lee `config.yaml` en cada petición y llama a `bedrock-agent-runtime` (`retrieve_and_generate` para la respuesta y `retrieve` para mostrar las puntuaciones) con las claves del `.env` del alumno. Los scripts de `aula/` (boto3) crean y borran usuarios, permisos y recursos en la cuenta hija `452654868747`. El código es material didáctico: corto, comentado en castellano y con identificadores en inglés.

**Tech Stack:** Python 3.12, uv, FastAPI, uvicorn, boto3, PyYAML, pytest. React 19, Vite, TypeScript, Tailwind 4, Vitest y Testing Library. Dev Containers (GitHub Codespaces) y GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-10-taller-bedrock-design.md`

## Global Constraints

- Región `eu-central-1`. Cuenta del taller `452654868747`, perfil local `taller-bedrock`. **Nunca** se usa la cuenta de gestión (la que tiene AWS Organizations) salvo para Organizations y Budgets.
- Sin modelos de Anthropic. Modelo por defecto: `eu.amazon.nova-lite-v1:0`; alternativas en `config.yaml`: `eu.amazon.nova-micro-v1:0` y `eu.amazon.nova-pro-v1:0` (únicos con cuota en la cuenta). Embeddings: Titan Text Embeddings V2.
- KB: Managed Knowledge Base si está en `eu-central-1` (se comprueba en la Tarea 11), si no S3 Vectors. `alta` permite ambos tipos y `baja` borra ambos.
- Prohibido OpenSearch Serverless (`aoss:*` denegado a los alumnos).
- Todo el texto que ve una persona (interfaz, errores, comentarios de `config.yaml`, mensajes de los scripts, materiales) va en **castellano**.
- Los tests nunca llaman a AWS. Una guarda en `tests/conftest.py` hace fallar cualquier petición HTTP real de botocore.
- Las tareas marcadas **[AWS · sesión principal]** escriben en la cuenta real. Las ejecuta la sesión principal, no un subagente, y pide confirmación a Sergi antes de cada escritura.
- `.env` y `aula/salida/` en `.gitignore`. Nunca se imprimen ni se commitean claves.
- Conventional Commits en castellano. Ramas `feature/<nombre>` desde `develop`. Claude fusiona a `develop` cuando la suite, la CI y la revisión están en verde. La release a `main` (`v1.0.0`) la revisa Sergi.
- Arranque del Codespace: del clic a la app abierta en **menos de 5 minutos**.
- Hasta **40 alumnos** a la vez.

## Review Focus

1. **`config.yaml` mal editado a mitad de clase** (YAML roto, tabuladores, `temperatura: alta`, `color: rojo`, campo borrado). La app sigue en pie y muestra un aviso en castellano con el campo y, si es un error de sintaxis, la línea. Al arreglarlo y recargar, vuelve a funcionar sin reiniciar. → Tareas 2 y 5.
2. **KB inexistente, de otro alumno, vacía o todavía sincronizando.** Si no existe: un error claro de tipo `knowledge_base`. Si está vacía: una respuesta "sin información", nunca una excepción. → Tarea 4.
3. **`.env` ausente o vacío, claves mal pegadas (con espacios) o ya revocadas.** Mensaje de tipo `credentials` que dice qué revisar. `arrancar` avisa antes de arrancar. → Tareas 3, 5 y 8.
4. **Límite de peticiones con 35 alumnos** (`ThrottlingException`, `ServiceQuotaExceededException`, `TooManyRequestsException`). Mensaje de tipo `throttled`, "espera unos segundos y vuelve a preguntar", y nunca un 500 genérico. → Tarea 3.
5. **Sesión caducada o configuración cambiada tras el descanso.** Si el `sessionId` ya no vale o el `configHash` cambió, la app reintenta sin sesión y avisa con `sessionReset: true`, sin error. → Tarea 4.

---

### Task 1: Comprobaciones previas en AWS y repo en GitHub [AWS · sesión principal]

Sin código: fija los valores que usan las demás tareas.

- [ ] **Step 1:** Comprobar con `aws bedrock list-inference-profiles --profile taller-bedrock` y `list-foundation-models` (solo lectura) que existen en `eu-central-1`: el perfil `eu.amazon.nova-lite-v1:0`, un perfil de Nova Pro o Micro, y al menos un modelo de Meta Llama y uno de Mistral (para el Playground). Apuntar los IDs exactos.
- [ ] **Step 2:** Mirar el precio y las condiciones de las **Managed Knowledge Bases** en la documentación y la página de precios de AWS. Hay que confirmar tres cosas: que se pueden crear desde la consola en `eu-central-1`, que aceptan una fuente S3 y que `RetrieveAndGenerate` y `Retrieve` funcionan con ellas. Decidir **S3 Vectors** o **Managed**. Si Managed tiene coste base por KB o por hora, se queda S3 Vectors.
- [ ] **Step 3:** Escribir lo decidido en el spec (§3, cuotas y almacén vectorial; §6.4, permisos) y en la cabecera *Global Constraints* de este plan (modelo por defecto y alternativos). Commit `docs: modelos y tipo de KB confirmados en la cuenta`.
- [ ] **Step 4 (confirmación de Sergi):** crear el repo público `sergipc22/taller-bedrock` con `gh repo create --public --source . --push`, subir `main` y `develop`, y fijar `develop` como rama por defecto.
- [ ] **Step 5:** Comprobar con `service-quotas list-requested-service-quota-change-history` el estado de la petición de tokens por minuto de Nova Lite (id `19237fe7643a45c7bad8d3a16153aa32D6aPOSCM`) y apuntarlo en el guion (Tarea 11).

---

### Task 2: Esqueleto Python, guarda de tests y lectura de `config.yaml`

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `config.yaml`, `.env.example`
- Create: `app/backend/taller/__init__.py`, `app/backend/taller/config.py`
- Create: `tests/conftest.py`, `tests/app/test_config.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class AssistantConfig: name: str; color: str; emoji: str; welcome: str; examples: list[str]`
  - `@dataclass(frozen=True) class BedrockConfig: knowledge_base_id: str; model_id: str; temperature: float; max_tokens: int; chunks: int`
  - `@dataclass(frozen=True) class Config: assistant: AssistantConfig; bedrock: BedrockConfig; instructions: str; fingerprint: str`
  - `class ConfigError(Exception): message: str; field: str | None; line: int | None`
  - `load_config(path: Path) -> Config`, que lanza `ConfigError`
  - `CONFIG_PATH` = la variable de entorno `TALLER_CONFIG`, o `config.yaml` en la raíz del repo.

`pyproject.toml` (uv): las dependencias son `fastapi`, `uvicorn[standard]`, `boto3` y `pyyaml`. El grupo `dev` lleva `pytest` y `httpx`. En `[tool.pytest.ini_options]` va `pythonpath = ["app/backend", "."]` y `testpaths = ["tests"]`.

`config.yaml`, con las claves en castellano y cada campo comentado (qué hace y qué valores admite):
```yaml
asistente:
  nombre: "Mi asistente"
  color: "#1e3a8a"
  emoji: "📚"
  bienvenida: "Pregúntame sobre mis documentos."
  preguntas_ejemplo:
    - "¿De qué tratan estos documentos?"
bedrock:
  knowledge_base_id: "PONAQUITUID"   # 10 caracteres, de la consola de Bedrock
  modelo: "eu.amazon.nova-lite-v1:0" # alternativas comentadas debajo (Tarea 1)
  temperatura: 0.2                    # 0 = preciso … 1 = creativo
  max_tokens: 800
  fragmentos: 5                       # cuántos trozos de tus documentos recibe el modelo
prompt: |
  Eres un asistente que responde en castellano, de forma clara y breve,
  usando solo la información de los documentos.
```

Reglas de validación, con los mensajes en castellano:
- `color` tiene que cumplir `^#[0-9a-fA-F]{6}$`.
- `temperatura` va de 0 a 1.
- `max_tokens` es un entero de 1 a 4096.
- `fragmentos` es un entero de 1 a 20.
- `knowledge_base_id` tiene que cumplir `^[0-9A-Z]{10}$`. Si vale `PONAQUITUID`, el mensaje es "Todavía no has puesto el ID de tu Knowledge Base".
- `modelo` y `prompt` no pueden estar vacíos.
- `preguntas_ejemplo` es opcional, con un máximo de 6.
- `emoji` es opcional.
- `fingerprint` es el sha256 de la sección `bedrock` y de `prompt`, en JSON con las claves ordenadas, y se queda con los 12 primeros caracteres. La sección `asistente` no entra: cambiar el color no reinicia la conversación.

- [ ] **Step 1: Write the failing tests** en `tests/app/test_config.py`:
  - `test_loads_example_config`: cargar el `config.yaml` del repo con el ID cambiado por `ABCDEFGHIJ` y comprobar `cfg.bedrock.chunks == 5` y `cfg.bedrock.model_id == "eu.amazon.nova-lite-v1:0"`.
  - `test_yaml_syntax_error_reports_line`: un YAML con un tabulador en la línea 3 → `ConfigError` con `e.line == 3`.
  - `test_invalid_temperature_names_field`: `temperatura: alta` → `e.field == "bedrock.temperatura"`.
  - `test_invalid_color`: `color: rojo` → `e.field == "asistente.color"`.
  - `test_missing_section`: sin `bedrock:` → `e.field == "bedrock"`.
  - `test_placeholder_kb_id_has_friendly_message`: con `PONAQUITUID` → `"Todavía no has puesto el ID" in e.message`.
  - `test_fingerprint_ignores_assistant_section`: cambiar `color` deja igual el `fingerprint`; cambiar `fragmentos` lo cambia.
  - `test_missing_file`: un fichero inexistente → `ConfigError` con un mensaje que contiene `config.yaml`.
- [ ] **Step 2:** Crear la guarda en `tests/conftest.py`. Es una fixture `autouse` que pone credenciales falsas (`AWS_ACCESS_KEY_ID=testing`…, `AWS_DEFAULT_REGION=eu-central-1`) y parchea `botocore.httpsession.URLLib3Session.send` para que lance `RuntimeError("Un test ha intentado llamar a AWS")`. Añadir `test_guard_blocks_real_calls` en `tests/test_guard.py`, que crea un cliente `sts`, llama a `get_caller_identity` y espera ese error.
- [ ] **Step 3:** Ejecutar `uv run pytest -q` → FAIL, porque `taller.config` todavía no existe.
- [ ] **Step 4:** Implementar `app/backend/taller/config.py` con `yaml.safe_load`. La línea de un error de sintaxis sale de `problem_mark.line + 1`.
- [ ] **Step 5:** Ejecutar `uv run pytest -q` → PASS.
- [ ] **Step 6:** Commit `feat: esqueleto y lectura validada de config.yaml`.

---

### Task 3: Plantilla del prompt, citas, ARN del modelo y traducción de errores

**Files:**
- Create: `app/backend/taller/prompt.py`, `app/backend/taller/citations.py`, `app/backend/taller/errors.py`, `app/backend/taller/models.py`
- Test: `tests/app/test_prompt.py`, `tests/app/test_citations.py`, `tests/app/test_errors.py`, `tests/app/test_models.py`

**Interfaces:**
- Produces:
  - `NO_INFO_MARKER = "SIN_RESPALDO:"`
  - `build_prompt_template(instructions: str) -> str`: devuelve las instrucciones del alumno, más la regla del marcador, más `$output_format_instructions$`, más `"Fragmentos recuperados:\n$search_results$"`. Si el alumno escribió `$search_results$` o `$output_format_instructions$`, se quitan de su texto para que cada marcador aparezca exactamente una vez.
  - `strip_no_info_marker(answer: str) -> tuple[str, bool]`, que devuelve `(texto, sin_respaldo)`, igual que en seguros.
  - `parse_citations(response: dict) -> list[dict]`. Cada cita tiene `{text, source, page: int | None, uri, supports: list[str]}`. Es una adaptación de `chatbot_seguros/backend/common/citations.py`, sin idioma ni póliza. `source` es el nombre del fichero tras la última `/`.
  - `class AppError(Exception): kind: Literal["config","credentials","knowledge_base","model","throttled","unknown"]; message: str; detail: str | None; status: int`
  - `translate_aws_error(exc: Exception) -> AppError`
  - `model_arn(model_id: str, region: str, account_id: str) -> str`: si el ID empieza por `eu.`, `us.`, `apac.` o `global.`, devuelve `arn:aws:bedrock:{region}:{account_id}:inference-profile/{model_id}`. Si no, `arn:aws:bedrock:{region}::foundation-model/{model_id}`.

Tabla de `translate_aws_error`. Los mensajes son de una frase y siempre dicen qué hacer:

| Entrada | kind | status |
|---|---|---|
| `NoCredentialsError`, `PartialCredentialsError`, `ClientError` con `UnrecognizedClientException` / `InvalidClientTokenId` / `InvalidSignatureException` / `ExpiredTokenException` | `credentials` | 401 |
| `ClientError` `AccessDeniedException` | `credentials` | 403 |
| `ResourceNotFoundException` cuyo mensaje menciona knowledge base | `knowledge_base` | 404 |
| `ValidationException` que menciona el modelo o el ARN, o `ResourceNotFoundException` del modelo | `model` | 400 |
| `ThrottlingException`, `ServiceQuotaExceededException`, `TooManyRequestsException` | `throttled` | 429 |
| cualquier otra | `unknown` | 502, con `detail` = el código y el mensaje de AWS |

- [ ] **Step 1: Write the failing tests:**
  - `test_template_contains_each_marker_once`: con instrucciones que ya traen `$search_results$`, cada marcador aparece `count == 1`, y el texto del alumno va antes de `$output_format_instructions$`.
  - `test_template_mentions_no_info_marker`.
  - `test_strip_marker_only_at_start`.
  - `test_parse_citations_groups_by_document_and_page`: tomar como modelo `chatbot_seguros/tests/backend/test_citations.py` y adaptar las aserciones a `page`.
  - `test_translate_throttling` → `kind == "throttled"` y `status == 429`.
  - `test_translate_no_credentials` → `credentials`.
  - `test_translate_kb_not_found` → `knowledge_base`.
  - `test_translate_unknown_keeps_detail`.
  - `test_model_arn_inference_profile` → `arn:aws:bedrock:eu-central-1:452654868747:inference-profile/eu.amazon.nova-lite-v1:0`.
  - `test_model_arn_foundation_model`.
- [ ] **Step 2:** Ejecutar `uv run pytest tests/app -q` → FAIL.
- [ ] **Step 3:** Implementar los cuatro módulos.
- [ ] **Step 4:** Ejecutar `uv run pytest -q` → PASS.
- [ ] **Step 5:** Commit `feat: plantilla del prompt, citas y errores de AWS en castellano`.

---

### Task 4: Servicio de preguntas a Bedrock

**Files:**
- Create: `app/backend/taller/bedrock.py`
- Test: `tests/app/test_bedrock.py`

**Interfaces:**
- Consumes: `Config` (Tarea 2); `build_prompt_template`, `strip_no_info_marker`, `parse_citations`, `model_arn`, `translate_aws_error`, `AppError` (Tarea 3).
- Produces:
  - `@dataclass class Answer: answer: str; grounded: bool; citations: list[dict]; session_id: str | None; config_hash: str; session_reset: bool; bedrock: dict`
  - `ask(question: str, config: Config, session_id: str | None, config_hash: str | None, *, agent_runtime, account_id: str, region: str) -> Answer`
  - `bedrock` = `{"request": <kwargs exactos de retrieve_and_generate>, "retrieved": [{"text", "source", "score"}], "latencyMs": int}`

Comportamiento:
1. Si `config_hash` no es `None` y es distinto de `config.fingerprint`, no se envía `session_id` y se marca `session_reset=True`.
2. Se llama a `retrieve_and_generate`. Usa `type="KNOWLEDGE_BASE"`, `numberOfResults=config.bedrock.chunks`, la `promptTemplate` de la Tarea 3 y `inferenceConfig.textInferenceConfig` con `temperature` y `maxTokens`. Si hay `sessionId`, se incluye.
3. Si esa llamada falla con un `ValidationException` que menciona la sesión (`session`), se reintenta una vez sin `sessionId` y con `session_reset=True`.
4. Después se llama a `retrieve`, con la misma KB, la misma pregunta y el mismo `numberOfResults`, para rellenar `retrieved` con su puntuación. Si esta llamada falla, se devuelve `retrieved=[]` sin romper la respuesta: el panel es secundario.
5. Si `strip_no_info_marker` detecta el marcador o no hay citas, `grounded=False` y `citations=[]`.
6. Cualquier otra excepción de AWS → `raise translate_aws_error(exc)`.

- [ ] **Step 1: Write the failing tests**, con `botocore.stub.Stubber` sobre un cliente real `bedrock-agent-runtime`:
  - `test_ask_returns_answer_with_citations_and_scores`.
  - `test_ask_sends_config_values`: el Stubber verifica `numberOfResults`, `temperature`, `maxTokens` y que el `modelArn` es de perfil de inferencia.
  - `test_changed_config_hash_drops_session`.
  - `test_invalid_session_retries_without_it`.
  - `test_no_info_marker_means_not_grounded`.
  - `test_empty_kb_is_not_grounded_not_error`: Bedrock devuelve el texto sin citas y `retrieve` no devuelve resultados.
  - `test_retrieve_failure_keeps_answer`.
  - `test_kb_not_found_raises_app_error`.
- [ ] **Step 2:** Ejecutar `uv run pytest tests/app/test_bedrock.py -q` → FAIL.
- [ ] **Step 3:** Implementar `ask` en unas 80 líneas, comentadas para un alumno: qué es cada parámetro y por qué hay dos llamadas.
- [ ] **Step 4:** Ejecutar `uv run pytest -q` → PASS.
- [ ] **Step 5:** Commit `feat: preguntas a Bedrock con citas, puntuaciones y sesión`.

---

### Task 5: API HTTP y servidor del frontend

**Files:**
- Create: `app/backend/taller/main.py`
- Test: `tests/app/test_api.py`

**Interfaces:**
- Consumes: `load_config`, `CONFIG_PATH`, `ConfigError` (Tarea 2); `ask`, `Answer` (Tarea 4); `AppError` (Tarea 3).
- Produces (contrato con el frontend, en camelCase):
  - `GET /api/assistant` → 200 `{name, color, emoji, welcome, examples, configHash}`. Si la configuración es inválida → 422 `{error: {kind: "config", message, field, line}}`.
  - `POST /api/ask` con `{question: str (1..1000), sessionId?: str | null, configHash?: str | null}` → 200 `{answer, grounded, citations, sessionId, configHash, sessionReset, bedrock}`. Si falla → `{error: {kind, message, detail}}` con el `status` del `AppError`; si es de configuración, 422 como arriba.
  - `GET /` y los estáticos: sirve `app/frontend/dist` si existe. Si no existe, responde una página de texto: "Falta compilar el frontend: ejecuta ./arrancar".
  - `create_app(*, config_path: Path, agent_runtime_factory: Callable[[], Any], account_id_factory: Callable[[], str]) -> FastAPI` permite inyectar dobles en los tests.
  - `app = create_app(...)` con los valores reales. Los clientes de boto3 se crean de forma perezosa con la región `AWS_REGION` (por defecto `eu-central-1`), y el `account_id` se obtiene una sola vez con `sts.get_caller_identity`.
- La configuración se lee en **cada** petición. Las claves del `.env` las carga `arrancar` como variables de entorno; el backend no lee el `.env`.

- [ ] **Step 1: Write the failing tests**, con `fastapi.testclient.TestClient` y `ask` sustituido:
  - `test_assistant_returns_public_config`.
  - `test_assistant_invalid_config_returns_422_with_line`.
  - `test_config_fixed_without_restart`: primero un fichero roto → 422; se reescribe bien → 200 en la misma instancia.
  - `test_ask_happy_path_shape`: comprueba las claves exactas del contrato.
  - `test_ask_empty_question_400`.
  - `test_ask_maps_app_error_status`: un `AppError(kind="throttled", status=429)` → 429 con `error.kind == "throttled"`.
  - `test_missing_credentials_message`: `account_id_factory` lanza `NoCredentialsError` → 401 `credentials`.
  - `test_root_without_dist_explains`.
- [ ] **Step 2:** Ejecutar → FAIL.
- [ ] **Step 3:** Implementar `main.py`.
- [ ] **Step 4:** Ejecutar `uv run pytest -q` → PASS. Hacer una prueba de humo: `uv run uvicorn taller.main:app --app-dir app/backend --port 8080` y `curl localhost:8080/api/assistant` → 200 o 422.
- [ ] **Step 5:** Commit `feat: API del asistente y servidor del frontend`.

---

### Task 6: Contexto de diseño y frontend del chat [UI · implementador Opus]

**Files:**
- Create: `PRODUCT.md`, `DESIGN.md` (los crea impeccable)
- Create: `app/frontend/` (Vite + React + TS + Tailwind 4 + Vitest), `src/api.ts`, `src/types.ts`, `src/brand.ts`, `src/chat/ChatPage.tsx`, `src/chat/AnswerView.tsx`, `src/chat/SourcesPanel.tsx`, `src/chat/segmentAnswer.ts`, `src/chat/ConfigErrorBanner.tsx`, `src/chat/ErrorNotice.tsx`, con sus `*.test.tsx`

**Interfaces:**
- Consumes: el contrato HTTP de la Tarea 5.
- Produces:
  - `src/types.ts` con `Assistant`, `Citation`, `AskResponse`, `BedrockTrace` y `ApiError`, que reflejan exactamente el contrato.
  - `api.ts` con `getAssistant(): Promise<Assistant | ApiError>` y `ask(body): Promise<AskResponse | ApiError>`.
  - `brand.ts` con `applyBrand(color: string)`, que fija `--color-primary` y `--color-on-primary` (blanco o casi negro según el contraste, como en `chatbot_seguros/frontend/src/brand.ts`), y pone el título y el emoji como favicon.

Antes de escribir la interfaz: `/impeccable init`, `/impeccable document` y `/impeccable hooks on`. Hay que leer el craft-floor de impeccable, aplicar el criterio de frontend-design y seguir `emil-design-eng` en los estados interactivos. Es una herramienta de trabajo: movimiento nítido y rápido. La referencia funcional es `chatbot_seguros/frontend/src/chat/` (`AnswerView`, `SourcesPanel`, `segmentAnswer`), sin i18n, sin Amplify, sin router y sin rastro del cliente. El texto va directamente en castellano.

Comportamiento:
- Cabecera con el emoji y el nombre. Mensaje de bienvenida. Preguntas de ejemplo como botones que rellenan el campo y lo envían.
- Conversación con turnos. Cada respuesta con respaldo lleva marcas numéricas, y debajo o al lado van las fuentes, con el documento, la página y el pasaje.
- Una respuesta sin respaldo se ve distinta y lleva el texto "No he encontrado esto en tus documentos".
- Botón "Nueva conversación". El `sessionId` y el `configHash` se guardan en el estado y se envían con cada pregunta.
- Si `sessionReset` viene a verdadero: aviso en línea "Has cambiado la configuración: empiezo una conversación nueva".
- Si `GET /api/assistant` devuelve 422: `ConfigErrorBanner` ocupa la página con el mensaje, el campo, la línea y "Corrige config.yaml y recarga la página".
- `ErrorNotice` para los errores de `ask`: un texto por `kind`, y para `throttled`, "Hay mucha gente preguntando a la vez: espera unos segundos y vuelve a intentarlo". La pregunta no se pierde del campo.
- El botón de enviar se desactiva mientras se espera la respuesta.

- [ ] **Step 1: Write the failing tests** (Vitest y Testing Library, con `fetch` simulado):
  - `segmentAnswer.test.ts`: tomar como modelo el de seguros.
  - `ChatPage.test.tsx`:
    - `renders welcome and examples`;
    - `clicking example sends question`;
    - `grounded answer shows markers and sources`;
    - `ungrounded answer shows notice`;
    - `throttled error keeps question and shows wait message`;
    - `config error shows banner with line`;
    - `session reset shows notice`;
    - `new conversation clears session`.
  - `brand.test.ts`: `light color gets dark text`, `dark color gets white text`.
- [ ] **Step 2:** Ejecutar `npm test --prefix app/frontend` → FAIL.
- [ ] **Step 3:** Implementar. Vite hace de proxy de `/api` a `localhost:8080` en desarrollo, y `npm run build` deja la salida en `app/frontend/dist`.
- [ ] **Step 4:** Ejecutar `npm test --prefix app/frontend` y `npm run build --prefix app/frontend` → PASS. Hacer capturas a 390 y 1440 px con un backend simulado y pasar `impeccable detect` sobre `app/frontend/src`.
- [ ] **Step 5:** Commit `feat: chat del asistente con citas y avisos en castellano`.

---

### Task 7: Panel "Qué se ha enviado a Bedrock" [UI · implementador Opus]

**Files:**
- Create: `app/frontend/src/chat/BedrockPanel.tsx`, `BedrockPanel.test.tsx`
- Modify: `app/frontend/src/chat/ChatPage.tsx` (montarlo en cada respuesta)

**Interfaces:**
- Consumes: `BedrockTrace` (Tarea 6), con la forma `{request, retrieved: [{text, source, score}], latencyMs}`.

Comportamiento:
- Plegado por defecto, con el título "Qué se ha enviado a Bedrock".
- Al abrirlo:
  - un resumen legible: modelo, temperatura, fragmentos pedidos y latencia en segundos;
  - "Fragmentos que encontró la búsqueda", ordenados por puntuación, con la puntuación en número (2 decimales) y en una barra, el documento y el texto recortado a ~300 caracteres y expandible;
  - "Petición completa (JSON)", que es la `request` formateada. En ella la `promptTemplate` se muestra entera, porque es lo que enseña cómo se ve el prompt real.
- Si `retrieved` viene vacío: "No se han podido recuperar las puntuaciones".

- [ ] **Step 1: Write the failing tests:**
  - `collapsed by default`;
  - `shows model temperature chunks latency`;
  - `lists retrieved chunks sorted by score with two decimals`;
  - `shows full json with prompt template`;
  - `empty retrieved shows message`.
- [ ] **Step 2:** Ejecutar → FAIL.
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** Ejecutar los tests y el build → PASS. Hacer capturas a 390 y 1440 px con el panel abierto. Seguir la lista de `emil-design-eng` en el despliegue del panel.
- [ ] **Step 5:** Commit `feat: panel con la petición y los fragmentos de Bedrock`.

---

### Task 8: Codespace, arranque, README y CI

**Files:**
- Create: `.devcontainer/devcontainer.json`, `arrancar` (bash, ejecutable), `README.md`, `.vscode/tasks.json`, `.github/workflows/ci.yml`
- Test: `tests/test_arrancar.sh` (bats o bash simple) o `tests/test_arrancar.py` con `subprocess`

**Interfaces:**
- Consumes: `taller.main:app` (Tarea 5) y `app/frontend` (Tareas 6 y 7).

`devcontainer.json`:
- imagen `mcr.microsoft.com/devcontainers/python:3.12`, con las features de Node LTS y de `uv`;
- `postCreateCommand` = `uv sync && npm ci --prefix app/frontend && npm run build --prefix app/frontend`;
- `forwardPorts: [8080]` y `portsAttributes."8080"` con `{label: "Asistente", onAutoForward: "openBrowser"}`;
- `customizations.codespaces.openFiles: ["README.md", "config.yaml"]`;
- `hostRequirements.cpus: 2`.

`arrancar`:
- si falta `.env`, lo copia de `.env.example` y termina con un mensaje en castellano que explica que hay que pegar las claves;
- si alguna clave está vacía o es el valor de ejemplo, termina con un mensaje que nombra la variable;
- si las claves llevan espacios al principio o al final, los quita;
- si falta `app/frontend/dist`, lo compila;
- carga el `.env` y ejecuta `uv run uvicorn taller.main:app --app-dir app/backend --host 0.0.0.0 --port 8080`.

`.vscode/tasks.json` tiene la tarea "Arrancar asistente" que ejecuta `./arrancar`.

`README.md` es la portada para el alumno: tres pasos (pegar las claves en `.env`, `./arrancar`, editar `config.yaml` y recargar), problemas frecuentes (puerto, claves, configuración) y una sección "Cómo funciona por dentro" con el diagrama navegador → backend → Bedrock y un mapa de `app/`.

CI (`push` y `pull_request`): `uv run pytest -q`, `npm ci && npm test && npm run build` en `app/frontend`.

- [ ] **Step 1: Write the failing tests** para `arrancar`, en un directorio temporal: `no env creates it and exits 1 with message`, `placeholder key exits 1 naming AWS_ACCESS_KEY_ID`, `whitespace trimmed`. `uv` se sustituye por un *stub* en el `PATH` que imprime sus argumentos.
- [ ] **Step 2:** Ejecutar → FAIL.
- [ ] **Step 3:** Implementar `arrancar`, el devcontainer, la tarea, el README y la CI.
- [ ] **Step 4:** Ejecutar los tests → PASS. Ejecutar `npx @devcontainers/cli build --workspace-folder .` en local y medir el tiempo de `postCreateCommand`. Si pasa de 4 minutos, cambiar el devcontainer para que use `app/frontend/dist` compilado y commiteado por la CI, y documentarlo en el README.
- [ ] **Step 5:** Commit `feat: Codespace listo para el alumno y CI`.

---

### Task 9: Script `alta` del aula

**Files:**
- Create: `aula/__init__.py`, `aula/policy.py`, `aula/alta.py`, `aula/sheet.py`, `aula/naming.py`
- Test: `tests/aula/test_policy.py`, `tests/aula/test_alta.py`, `tests/aula/test_sheet.py`

**Interfaces:**
- Produces:
  - `naming.py`:
    - `user_name(session: str, n: int) -> str`, que devuelve `f"taller-{session}-alumno{n:02d}"`;
    - `group_name(session) -> str`, que devuelve `f"taller-{session}"`;
    - `DOCS_BUCKET = "taller-bedrock-docs-452654868747"`;
    - `KB_ROLE = "taller-bedrock-kb"`;
    - `PERMANENT_TAG = ("taller", "permanente")`.
  - `policy.py`:
    - `student_policy(account_id: str, region: str) -> dict`, la política del grupo de alumnos;
    - `kb_role_trust(account_id) -> dict` y `kb_role_policy(account_id, region) -> dict`, el rol de servicio de la KB.
  - `alta.py`: `main(argv)`, que se usa como `uv run python -m aula.alta --sesion <id> --alumnos <N> [--perfil taller-bedrock]`. Por dentro, `provision(session, count, *, iam, s3, sts) -> list[StudentCredentials]`.
  - `sheet.py`: `render_sheets(students: list[StudentCredentials], console_url: str, region: str) -> str`, un HTML imprimible con un alumno por página.
  - `@dataclass StudentCredentials: user: str; password: str; access_key_id: str; secret_access_key: str; s3_prefix: str`

`student_policy` debe cumplir estos puntos (el ajuste fino es de la Tarea 10):
- `bedrock:*` sobre `*`, menos las acciones de agentes, ajuste fino, *provisioned throughput* y guardrails, que van en un `Deny`.
- S3: `ListBucket` en `DOCS_BUCKET` con la condición `s3:prefix` = `${aws:username}/*`, y lectura y escritura en `arn:aws:s3:::DOCS_BUCKET/${aws:username}/*`. También `s3:ListAllMyBuckets` y `GetBucketLocation`, que la consola necesita.
- `s3vectors:*` sobre `*`.
- `iam:PassRole` solo sobre `arn:aws:iam::<cuenta>:role/taller-bedrock-kb`, y `iam:ListRoles` para que la consola lo muestre.
- `Deny` explícito de `aoss:*`, `iam:CreateRole`, `iam:AttachRolePolicy`, `iam:PutRolePolicy` y de cualquier región distinta de `eu-central-1` (condición `aws:RequestedRegion`, con excepción para los servicios globales que la consola necesita).
- Opcional, si existe la vía de la Tarea 1: `bedrock:*` para Managed KB.

`provision` es idempotente:
- crea el bucket si falta (privado, con cifrado SSE-S3 y etiqueta permanente);
- crea el rol de la KB si falta;
- crea el grupo con la política *inline*;
- por cada alumno: usuario, grupo, perfil de acceso a la consola con contraseña aleatoria de 16 caracteres y sin cambio obligatorio, y una clave de acceso. Si el usuario ya existía, no le crea otra clave y lo indica.

La salida va a `aula/salida/<sesion>/hojas.html`, con permisos `0600`.

- [ ] **Step 1: Write the failing tests:**
  - `test_policy.py`:
    - `test_denies_opensearch_serverless`;
    - `test_passrole_only_kb_role`;
    - `test_s3_scoped_to_username_prefix`;
    - `test_region_locked`;
    - `test_policy_is_valid_json_under_6144_chars` (el límite de una política *inline* de grupo).
  - `test_alta.py`, con dobles en memoria de `iam`, `s3` y `sts` (clases simples que registran las llamadas):
    - `test_creates_n_users_in_group`;
    - `test_idempotent_second_run_creates_nothing_new`;
    - `test_bucket_and_role_tagged_permanent`;
    - `test_output_file_mode_600`.
  - `test_sheet.py`: `test_one_page_per_student`, `test_contains_console_url_and_prefix`.
- [ ] **Step 2:** Ejecutar `uv run pytest tests/aula -q` → FAIL.
- [ ] **Step 3:** Implementar. Los mensajes del script van en castellano.
- [ ] **Step 4:** Ejecutar `uv run pytest -q` → PASS.
- [ ] **Step 5:** Commit `feat: alta de alumnos con permisos mínimos y hojas imprimibles`.

---

### Task 10: Script `baja` del aula

**Files:**
- Create: `aula/baja.py`
- Test: `tests/aula/test_baja.py`

**Interfaces:**
- Consumes: `naming.py` (Tarea 9).
- Produces: `main(argv)`, que se usa como `uv run python -m aula.baja --sesion <id> [--perfil taller-bedrock]`. Por dentro:
  - `plan_cleanup(session, *, iam, s3, bedrock_agent, s3vectors) -> CleanupPlan`;
  - `execute(plan, *, clients) -> CleanupReport`.

Comportamiento:
- **`plan_cleanup` solo lee.** Reúne:
  - las KBs sin la etiqueta permanente, con sus fuentes de datos;
  - los vector buckets e índices de S3 Vectors sin la etiqueta permanente y que no use la KB permanente;
  - los objetos bajo el prefijo de cada usuario de la sesión;
  - los usuarios del grupo de la sesión, con sus claves y su perfil de acceso;
  - el grupo.
- **Muestra el plan** agrupado y con totales, y pide escribir `BORRAR` para seguir.
- **`execute` borra en orden:** fuentes de datos, KBs (y espera a que desaparezcan), índices, vector buckets, objetos de S3, claves, perfiles de acceso, salida del grupo, usuarios y grupo.
- **No se para en el primer fallo:** cada fallo va al `CleanupReport`, y al final se listan los fallos.
- **No toca nunca** nada con la etiqueta permanente, el bucket de documentos, el rol de la KB ni nada de otra sesión.

- [ ] **Step 1: Write the failing tests**, con dobles en memoria:
  - `test_plan_excludes_permanent_kb_and_its_vector_bucket`;
  - `test_plan_only_session_users`;
  - `test_requires_typed_confirmation` (si la entrada es `si`, no borra nada);
  - `test_execute_order_kb_before_vector_bucket`;
  - `test_failure_continues_and_is_reported`;
  - `test_second_run_finds_nothing`.
- [ ] **Step 2:** Ejecutar → FAIL.
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** Ejecutar `uv run pytest -q` → PASS.
- [ ] **Step 5:** Commit `feat: baja de la sesión con confirmación y orden seguro`.

---

### Task 11: Ensayo real de punta a punta y KB de ejemplo [AWS · sesión principal]

Depende de las Tareas 1 a 10, fusionadas en `develop` y subidas a GitHub. Cada escritura en AWS se confirma con Sergi.

- [ ] **Step 1:** Preparar `materiales/documentos-ejemplo/`: 3 o 4 PDFs breves y sin derechos de autor (p. ej. un reglamento de un juego de mesa propio redactado para el taller y una guía ficticia de uso de la biblioteca del instituto) y un `LEEME.md` con su origen.
- [ ] **Step 2 (confirmación):** Ejecutar `uv run python -m aula.alta --sesion ensayo --alumnos 1`.
- [ ] **Step 3:** Con las credenciales del alumno de prueba (perfil temporal `taller-ensayo` en `~/.aws/config`, y en la consola con Playwright): crear la KB desde la consola como lo haría un alumno, con el rol existente y el almacén elegido en la Tarea 1. Subir los documentos de ejemplo a su prefijo y sincronizar. Probar el Playground con Nova Lite y un modelo de Llama o Mistral. Por cada permiso que falte: ajustar `student_policy` con un test que lo fije, volver a ejecutar `alta` y repetir. **Hacer capturas para la guía** en cada paso.
- [ ] **Step 4:** Abrir un Codespace del repo con la cuenta de Sergi, pegar las claves del alumno de prueba, `./arrancar`, poner el ID de la KB y hacer preguntas: con respaldo, sin respaldo y con la configuración rota. Medir el tiempo del clic a la app abierta (debe ser menos de 5 minutos). Hacer capturas.
- [ ] **Step 5:** Crear la **KB de ejemplo permanente** (`taller-ejemplo`, con la etiqueta permanente) con los documentos de ejemplo, y apuntar su ID en el guion.
- [ ] **Step 6 (confirmación):** Ejecutar `uv run python -m aula.baja --sesion ensayo`. Comprobar con listados de solo lectura que no queda ninguna KB, vector bucket, usuario ni objeto de la sesión, y que la KB de ejemplo sigue viva.
- [ ] **Step 7:** Los cambios de política, en una rama `fix/politica-alumnos` con sus tests. Commit y PR.

---

### Task 12: Guion del profesor

**Files:**
- Create: `materiales/guion-profesor.md`

Contenido:
- **Preparación**, con fechas: la víspera, `alta` para cada sesión, la lista de comprobación previa (región, modelos, KB de ejemplo, presupuesto, estado de la cuota) y la impresión de las hojas.
- **Agenda minuto a minuto** del §5 del spec, con qué decir en cada bloque para cada grupo (§5.1) y la **sincronización escalonada por filas**, con el orden y la frase exacta para el error de límite.
- **Planes B** (§5.2): el ID de la KB de ejemplo, qué hacer si un Codespace no arranca y los modelos alternativos.
- **Cierre**: el coste real de la sesión, con dónde mirarlo, y `baja`.
- **Referencia rápida**: los errores típicos de los alumnos y su solución.

- [ ] **Step 1:** Escribirlo con los IDs y las capturas de la Tarea 11.
- [ ] **Step 2:** Comprobar que cada bloque del §5 y cada plan B del §5.2 aparece. Commit `docs: guion del profesor`.

---

### Task 13: Guía del alumno en formato Berlín

**Files:**
- Create: `materiales/guia-alumno.docx`, `materiales/guia-alumno.pdf`

- [ ] **Step 1:** Invocar la skill `practicas-formato-berlin` y escribir la guía, con un apartado por bloque práctico y las capturas de la Tarea 11:
  - abrir el Codespace (con el enlace directo `https://codespaces.new/sergipc22/taller-bedrock`);
  - Playground con el reto de los 3 modelos;
  - crear la KB, con el paso de esperar a su fila para sincronizar;
  - pegar las claves y arrancar;
  - personalizar `config.yaml`;
  - los experimentos guiados (1 frente a 10 fragmentos, prompt estricto frente a laxo, pregunta fuera de tema, cambio de modelo, panel de Bedrock);
  - la prueba cruzada (hacer público el puerto).

  Cada bloque termina con una casilla "¿Lo tienes?".
- [ ] **Step 2:** Revisarla contra el §5 del spec y contra lo que se vio en el ensayo real. Commit `docs: guía del alumno`.

---

### Task 14: Diapositivas en formato Berlín (si da tiempo antes del martes)

**Files:**
- Create: `materiales/diapositivas.pptx`

- [ ] **Step 1:** Invocar la skill `diapositivas-formato-berlin`. Contenido:
  - qué es un LLM y qué es Bedrock;
  - el catálogo de modelos, con una nota de que los de Anthropic exigen un formulario de primer uso;
  - tokens y coste;
  - qué es un RAG, con un diagrama;
  - la arquitectura de la app (navegador → backend en el Codespace → Bedrock) y por qué las claves no van en el navegador;
  - el cierre con los agentes y el curso de IA y Big Data.

  Con una versión más visual para DAW/DAM en las notas del orador.
- [ ] **Step 2:** Commit `docs: diapositivas del taller`.

---

### Cierre

- [ ] `superpowers:verification-before-completion`: la suite y la CI en verde, y el ensayo real completo, con su evidencia.
- [ ] Revisión final de toda la rama con Fable (u Opus si no está disponible).
- [ ] Release `develop` → `main` con la etiqueta `v1.0.0`. **Sergi la revisa antes de fusionar.**
- [ ] Después del taller (no bloquea): E2E con Playwright en Docker, CI del devcontainer e imagen en GHCR si el arranque lo necesita.
