# Guion del profesor: taller de Amazon Bedrock (3 h)

Para leer la víspera y mirar de reojo en clase. Dos sesiones: **martes 2026-12-15** (IA y Big Data, ~15) y **miércoles 2026-12-16** (DAW/DAM, ~35). Ambos números son supuestos: ajusta `--alumnos`.

Datos fijos: cuenta hija `452654868747`, región `eu-central-1`, perfil local `taller-bedrock`, bucket de documentos `taller-bedrock-docs-452654868747`, Codespaces: <https://codespaces.new/sergipc22/taller-bedrock>.

> Los nombres exactos de botones de la consola se confirman en el ensayo de consola (`materiales/ensayo-consola.md`). Donde no están confirmados lo indico como "(nombre exacto: pendiente del ensayo de consola)". Aún no hay capturas en este documento.

---

## 0. Pendiente antes del martes

- [ ] **Caso de soporte de RPM**: ¿concedido? Se pidió Nova Lite >= 200 y Micro/Pro >= 100 (hoy 20 / 20 / 25, no ampliables desde Service Quotas). Si no está, aplica el reparto por modelos también el martes si hace falta.
- [ ] **Ensayo de la consola**: nombres exactos de botones y capturas (`materiales/ensayo-consola.md`). Después, completar los huecos marcados de este guion.
- [ ] **Prueba de Codespace con las claves del alumno de ensayo**: del clic a la app en menos de 5 min.
- [ ] **`baja --sesion ensayo`** tras los ensayos (revisa el plan antes de confirmar). **Nunca ejecutes `baja` con alumnos de cualquier sesión conectados**: borra KBs y vector buckets de toda la cuenta (ver sección 5).

---

## 1. Preparación

### 1.1 Víspera del martes (lunes 2026-12-14)

| Qué | Comando / acción |
|---|---|
| Alta martes | `uv run python -m aula.alta --sesion martes --alumnos 17` (15 alumnos + 2 de reserva: el 16 es tuyo, el 17 es de repuesto) |
| Hojas | `aula/salida/martes/hojas.html` (permisos 0600): imprimir y recortar una por alumno y la de repuesto (alumno17). La 16 no se reparte: es tu alumno de reserva para comprobar y proyectar |
| KB de ejemplo | `uv run python -m aula.ejemplo` (idempotente: comprueba y repara) |
| Lista previa | sección 1.3 |

### 1.2 Víspera del miércoles (martes 2026-12-15, por la tarde-noche)

| Qué | Comando / acción |
|---|---|
| Alta miércoles | `uv run python -m aula.alta --sesion miercoles --alumnos 37` (35 alumnos + 2 de reserva: el 36 es tuyo, el 37 de repuesto) |
| Hojas | `aula/salida/miercoles/hojas.html`: imprimir y recortar; no repartas la 36 (tuya) y guarda la 37 de repuesto. Si repites `alta`, escribe `hojas-<timestamp>.html` solo con las credenciales nuevas |
| Lista previa | repetir la sección 1.3 con tu alumno de reserva del miércoles (sobre todo el punto de cuota) |
| Baja martes | `baja --sesion martes` al acabar el martes, antes del alta del miércoles o sin alumnos conectados; **nunca durante la sesión del miércoles** (ver sección 5) |

Notas de `alta`: se puede repetir sin miedo (no regenera claves de quien ya las tiene, solo reaplica la política; si ya existe `hojas.html`, la nueva hoja va a `hojas-<timestamp>.html` solo con las credenciales nuevas). Crea `taller-<sesion>-alumnoNN`, el grupo y un rol de KB por alumno `taller-bedrock-kb-taller-<sesion>-alumnoNN`. Id de sesión: minúsculas, dígitos y guiones, máx. 30.

### 1.3 Lista de comprobación previa

- [ ] **Región** `eu-central-1` (Fráncfort) en la consola y en los comandos.
- [ ] **Modelos**: acceso a Nova Micro, Lite y Pro (los de `config.yaml` con prefijo `eu.`). Verificado el 2026-12-14: 8 llamadas seguidas por modelo con `eu.amazon.nova-{micro,lite,pro}` como alumno funcionaron; el perfil entre regiones va con la política de alumno, sin acción extra. Prueba una pregunta en el Playground con cada uno.
- [ ] **KB de ejemplo responde** (ID `BNTJBJU5GY`, nombre `taller-ejemplo`):
  ```
  AWS_PROFILE=taller-bedrock aws bedrock-agent-runtime retrieve --knowledge-base-id BNTJBJU5GY --retrieval-query text=fianza --region eu-central-1
  ```
  Debe devolver fragmentos de `normas-aula-informatica.pdf`. Si no: `uv run python -m aula.ejemplo`.
- [ ] **Presupuesto**: AWS Budgets `taller-bedrock` (30 USD/mes, alertas 50/80/100 % a tu correo) activo. Vive en la cuenta de **gestión** (`064032699935`), filtrado a la cuenta hija.
- [ ] **Cuota RPM**: estado del caso de soporte (sección 0).
- [ ] **Codespace limpio**: abre el enlace con una cuenta distinta, `./arrancar`, claves de tu alumno de reserva (`taller-martes-alumno16`; el miércoles `taller-miercoles-alumno36`), comprueba la pestaña "Asistente" con la KB de ejemplo.
- [ ] **Sin secretos en Lambda**: no crees en la cuenta del taller funciones Lambda con secretos en variables de entorno: los alumnos pueden listarlas (`lambda:ListFunctions`, para quitar un aviso de la consola).
- [ ] **Aula**: proyector, wifi, que los alumnos tengan cuenta de GitHub (basta la gratuita), hojas impresas.

---

## 2. Agenda minuto a minuto

Igual para los dos grupos; cambia la profundidad.

### 0:00 - 0:20 Intro (20 min)
- **Hacer:** al minuto ~5 cada alumno abre el enlace de Codespaces para que arranque en segundo plano (tarda unos minutos).
- **Qué decir (común):** qué es un LLM; Bedrock = catálogo de modelos tras una API; tokens = unidad de coste y de límite; Nova Micro/Lite/Pro como escalera precio/capacidad.
- **DAW/DAM (mié):** visual, sin matemáticas; los embeddings se cuentan con una analogía (mapa donde lo parecido queda cerca).
- **IA y Big Data (mar):** más corto; ahorra 5 min para los experimentos del bloque de la app.

### 0:20 - 0:50 Playground (30 min)
- **Hacer:** inicio de sesión con la hoja (URL, usuario, contraseña) en eu-central-1. Mismo prompt a Nova Micro, Lite y Pro; temperatura 0 vs 1; prompt del sistema ("responde como un pirata"). Reto guiado.
- **Qué decir:** compara calidad, latencia y coste, no solo la respuesta. La temperatura cambia la variabilidad, no la verdad.
- **Miércoles, reparto por filas (cuota 20 RPM por modelo):** filas impares Nova Lite, filas pares Nova Micro. Nova Pro solo de forma puntual (25 RPM), una fila cada vez, o tú en el proyector. Es el mismo reparto que se usará luego en `config.yaml`.
- **Martes:** 15 alumnos; con 20 RPM caben, pero si hay throttling aplica el mismo reparto.
- **Si dan throttling:** "Es el límite de peticiones por minuto de la cuenta; espera unos segundos y reintenta".
- Dato útil: en la prueba "Test" de la consola de Bedrock, Nova Lite con el prompt por defecto puede mostrar texto interno tipo `Action: GlobalDataSource.search(...)` antes de la respuesta. La app no lo hace porque controla su propia plantilla de prompt: buen gancho para el bloque de la app.

### 0:50 - 1:05 Qué es un RAG (15 min)
- **Hacer:** diagrama en pizarra: documento -> fragmentos -> embeddings -> búsqueda -> generación con citas.
- **Qué decir:** el modelo no "sabe" tus documentos; se le pasan los fragmentos relevantes en el prompt. Sin respaldo en los documentos debería decir que no lo sabe.
- **mar:** añade tamaño de fragmento y puntuación de recuperación.
- **mié:** quédate en el diagrama y la analogía.

### 1:05 - 1:40 Su Knowledge Base (35 min)
- **Hacer, en la consola (cada alumno con su usuario):**
  1. S3 -> bucket `taller-bedrock-docs-452654868747` -> **su carpeta** `<usuario>/`; subir sus documentos (o los 3 PDF de `materiales/documentos-ejemplo/`) (nombre exacto de botones: pendiente del ensayo de consola).
  2. Bedrock -> Knowledge Bases -> crear una KB con vector store. **No** "Managed knowledge base" (la primera sync de 3 PDF tardó más de 17 min sin indexar; con S3 Vectors, 6 s) (nombre exacto: pendiente del ensayo de consola).
  3. Rol: **Use an existing service role** -> `taller-bedrock-kb-<su usuario>`. La opción por defecto "crear rol nuevo" falla: tienen prohibido crear roles.
  4. Origen S3: **su carpeta** `s3://taller-bedrock-docs-452654868747/<usuario>/`. Si eligen el bucket entero, la sync falla (su rol solo lista su carpeta).
  5. Embeddings: Titan Text Embeddings V2. Vector store: Quick create -> Amazon S3 Vectors (nombre exacto: pendiente del ensayo de consola).
  6. Sync y prueba en la consola.
- **Sincronización escalonada por filas** (límite de cuenta: 5 syncs simultáneas y `StartIngestionJob` a 0,1/s, no ampliables). Una sync de 3 PDF tarda ~6 s.
  - Orden: fila 1, fila 2, ... de delante atrás; filas de ~5 alumnos.
  - Una fila cada ~60 s (si una sync tarda más de ~50 s, por documentos grandes, haz pausa entre filas para que no corran más de 5 a la vez); dentro de la fila, uno cada ~10 s, de izquierda a derecha, contando en voz alta ("ahora tú").
  - mar: 3 filas, unos 3 min. mié: 7 filas, unos 7 min; mientras espera su fila, cada alumno repasa la configuración.
  - **Frase exacta para el error de límite** (ThrottlingException, "Too many requests" o ConflictException al pulsar Sync): **"Espera 30 segundos y vuelve a pulsar Sync; no pulses varias veces"**.
- **Qué decir:** la sync trocea, calcula embeddings y los guarda en S3 Vectors. La consola no tiene permisos de más: solo ven lo suyo (la raíz del bucket lista nombres de carpetas, no su contenido).
- **Plan B si la KB falla:** ver sección 4 (KB de ejemplo).

### 1:40 - 1:50 Descanso (10 min)
- Aprovecha para ver quién no tiene KB lista o Codespace funcionando y reasígnalos (parejas / KB de ejemplo).

### 1:50 - 2:30 Su app (40 min)
- **Hacer:**
  1. Codespace abierto -> `./arrancar` (crea `.env`) -> pegar AccessKey y Secret de la hoja (sin comillas ni espacios) -> `./arrancar` otra vez -> pestaña "Asistente" (puerto 8080).
  2. Editar `config.yaml` (no hace falta reiniciar; recargar la página): `knowledge_base_id` (10 caracteres), nombre, color, emoji, bienvenida, prompt, preguntas de ejemplo.
  3. **Miércoles: modelo por filas**: impares `eu.amazon.nova-lite-v1:0`, pares `eu.amazon.nova-micro-v1:0` (editar `bedrock.modelo`).
  4. Experimentos guiados: 1 frente a 10 `fragmentos`; prompt estricto frente a laxo; pregunta fuera de tema ("¿Quién ganó el Mundial de 2010?" debe marcarse "sin respaldo"); cambio de modelo; panel "Qué se ha enviado a Bedrock".
  5. Recorrido por `app/`.
- **Qué decir:** las claves están solo en el backend (`.env`); el navegador nunca las ve. La app responde en ~1,5 s.
- **mié (DAW/DAM):** el recorrido se centra en la arquitectura navegador -> backend FastAPI -> Bedrock y en por qué las claves no van en el navegador.
- **mar (IA y Big Data):** más tiempo en experimentos (tamaño/número de fragmentos, puntuación de los recuperados, comparación de modelos por coste y latencia); el recorrido entra en `backend/taller/bedrock.py` y la llamada a `RetrieveAndGenerate`.
- **Preguntas de prueba** con los PDF de ejemplo: ¿Cuánto es la fianza del portátil? ¿Cuántos libros puede llevarse un alumno de FP? ¿Qué hace la carta de lluvia?

### 2:30 - 2:50 Prueba cruzada (20 min)
- **Hacer:** en la pestaña "Puertos" del Codespace: clic derecho en 8080 -> Visibilidad del puerto -> **Público**; compartir la URL con un compañero (nombre exacto del menú: pendiente de la prueba de Codespace). Intentan que el asistente del otro se invente cosas.
- **Qué decir:** un puerto público expone el chat a cualquiera con la URL, y gasta tu cuota. Ciérralo (Privado) al terminar.
- Ojo: si un asistente de otro usa su modelo, el límite RPM es del modelo en toda la cuenta, no del alumno.

### 2:50 - 3:00 Cierre (10 min)
- **Qué decir:** qué hemos montado (Playground -> KB -> app), cuánto ha costado (sección 5), agentes como siguiente paso. **mar:** qué se hace en IA y Big Data (evaluación de RAG, chunking, métricas). **mié:** cómo integrarlo en una app web.
- Pide que cierren sesión de la consola y paren el Codespace.

---

## 3. Qué cambia de un grupo a otro (resumen)

| Bloque | Martes (IA y Big Data, ~15) | Miércoles (DAW/DAM, ~35) |
|---|---|---|
| Intro | Corta | Visual, analogías, sin matemáticas |
| Playground | Todos con Lite; Pro: comparar en tandas si hay throttling | Filas impares Lite, pares Micro; Pro solo puntual |
| Sync KB | 3 filas, ~3 min | 7 filas, ~7 min |
| App | Experimentos de fragmentos, puntuación, coste/latencia | Arquitectura y claves en backend |
| Cierre | Qué se hace en IA y Big Data | Integración en apps |

---

## 4. Planes B

| Problema | Qué haces |
|---|---|
| **KB que no se crea o no sincroniza** | KB de ejemplo, ID **`BNTJBJU5GY`**. El alumno abre `config.yaml` y cambia **solo** `bedrock.knowledge_base_id: "BNTJBJU5GY"` (sustituye `PONAQUITUID`). Recarga la página del asistente. Sigue con la app: nombre, color, prompt, preguntas con los 3 PDF de ejemplo. |
| **Codespace que no arranca** o cuota agotada | Trabaja en pareja con quien lo tenga. No hay app compartida. Si es cuota, avisa al alumno de que es la cuota gratuita mensual de GitHub. |
| **Modelo sin acceso o con throttling** | En `config.yaml` comenta el modelo actual y descomenta una alternativa: `eu.amazon.nova-micro-v1:0` (más barato y rápido, respuestas más simples) o `eu.amazon.nova-pro-v1:0` (más capaz, más caro y lento). Recarga. |
| **Throttling general el miércoles** (20 RPM) | Reparto por filas: impares Lite, pares Micro. Pide pausas de unos segundos entre preguntas. |
| **Cuota agotada o AWS caído** | Cuota agotada: que todos paren 1 min y proyecta tú con tu Codespace de profesor (alumno de reserva, KB de ejemplo). AWS caído: sigue con el diagrama de RAG y el recorrido por `app/` sin llamadas. |
| **Credenciales de un alumno rotas** | Dale la hoja del alumno de repuesto (17 el martes, 37 el miércoles). |

---

## 5. Cierre y limpieza

### Coste real
- Estimación orientativa por sesión: de céntimos a pocos dólares (Nova Lite/Micro, embeddings Titan y S3 Vectors son baratos).
- **Dónde mirarlo:** cuenta de **gestión** (`064032699935`) -> Billing -> Cost Explorer, filtrando por la cuenta vinculada `452654868747`. Llega con **hasta 24 h de retraso**: dile a los alumnos una cifra aproximada y confirma al día siguiente.
- Alertas: AWS Budgets `taller-bedrock` (30 USD/mes, 50/80/100 %) a tu correo.

### Baja
```
uv run python -m aula.baja --sesion martes
```
- **Nunca ejecutes `baja` con alumnos de cualquier sesión conectados.** Solo usuarios, roles de KB, grupo y objetos de S3 son por sesión; las KBs y los vector buckets se borran de **toda la cuenta** (todos los que no llevan la etiqueta `taller=permanente`, salvo el vector bucket de ejemplo), también los de la otra sesión.
- Muestra el plan (KBs, fuentes de datos, vector buckets/índices, documentos, usuarios, claves, roles de KB y grupo) y pide confirmación (escribes `BORRAR`). Léelo antes de confirmar.
- **Nunca toca:** la KB de ejemplo (`BNTJBJU5GY`), su rol `taller-bedrock-ejemplo-kb`, su vector bucket `taller-ejemplo-vectores`, lo etiquetado como permanente, el bucket de documentos ni otra sesión.
- Si no puede borrar algo, lo informa: **vuelve a ejecutar `baja` antes de limpiar a mano** (solo borra lo que queda).
- `baja --sesion martes` al acabar el martes (antes del alta del miércoles o sin nadie conectado); `baja --sesion miercoles` al acabar el miércoles; `baja --sesion ensayo` pendiente (sección 0).
- Las hojas impresas contienen claves: tritura las que sobren.

---

## 6. Referencia rápida de errores

### Mensajes de la app (literales, `app/backend/taller/errors.py`)

| Lo que ve el alumno | Causa | Solución |
|---|---|---|
| "Las credenciales de AWS no son válidas o han caducado: vuelve a copiarlas en el fichero .env." | Claves mal copiadas, con comillas/espacios, o desactivadas | Recopiar de la hoja sin comillas ni espacios; reiniciar `./arrancar`. Si persiste: borra la clave de acceso de ese alumno (consola IAM, o `AWS_PROFILE=taller-bedrock aws iam delete-access-key --user-name taller-<sesion>-alumnoNN --access-key-id …`) y repite `alta`: escribe un `hojas-<timestamp>.html` solo con la clave nueva; o dale la hoja del alumno de repuesto |
| "Tu usuario de AWS no tiene permiso para esta operación: pide al profesor que revise tus permisos." | KB de otro alumno, modelo no permitido o política sin aplicar (viene de RetrieveAndGenerate o del modelo) | Mirar la acción en el detalle; que use su propia KB y los modelos Nova; repite `alta` para reaplicar la política |
| "AWS está limitando las peticiones: espera unos segundos y vuelve a intentarlo." | Throttling por RPM del modelo | Esperar; reparto Lite/Micro por filas; modelo alternativo (sección 4) |
| "No se encuentra la base de conocimiento: revisa «knowledge_base_id» en config.yaml." | ID mal copiado o la KB no existe | 10 caracteres, mayúsculas y cifras, sin espacios; plan B `BNTJBJU5GY` |
| "El modelo no es válido o no está disponible: revisa «modelo» en config.yaml." | Modelo mal escrito o sin acceso | Usar `eu.amazon.nova-lite-v1:0` (con prefijo `eu.`) |
| "AWS ha devuelto un error inesperado: copia el detalle y consúltalo con el profesor." | Otro error de AWS | Que copie el detalle y mírala |
| Error de configuración con el valor que falla | `config.yaml` mal | Revisar `knowledge_base_id` y la sangría (espacios) del YAML |

### Otros síntomas (no son mensajes de la app)

| Síntoma | Causa | Solución |
|---|---|---|
| `./arrancar` dice que falta una clave | `.env` vacío o con `PEGA_AQUI...` | Pegar las claves después de `=`, sin comillas ni espacios |
| No abre el navegador o puerto ocupado | Otro `./arrancar` en marcha | Pestaña "Puertos", abrir 8080; `Ctrl+C` al otro |
| Al crear la KB falla el rol | Dejó "crear rol nuevo" | Use an existing service role -> `taller-bedrock-kb-<su usuario>` |
| La sync acaba en Failed con un error de acceso (AccessDenied / ListBucket) en los detalles de la sync | Eligió el bucket entero | Origen S3 = su carpeta `<usuario>/` |
| "Too many requests" / ConflictException al pulsar Sync | Límite de sincronizaciones de la cuenta | **"Espera 30 segundos y vuelve a pulsar Sync; no pulses varias veces"** |
| Sale "Managed knowledge base" | Opción más lenta | No elegirla; vector store -> S3 Vectors |
| Respuesta "sin respaldo" | Los documentos no cubren la pregunta | Es lo esperado; probar con una pregunta de los documentos |
| El asistente de un compañero no abre | Puerto no público | Visibilidad del puerto -> Público |
