# Guion del profesor: taller de Amazon Bedrock (3 h)

Para leer la víspera y mirar de reojo en clase. Dos sesiones: **martes 2026-12-15** (IA y Big Data, ~20) y **miércoles 2026-12-16** (DAW/DAM, ~35). Ambos números son supuestos: ajusta `--alumnos`.

Datos fijos: cuenta hija `452654868747`, región `eu-central-1`, perfil local `taller-bedrock`, bucket de documentos `taller-bedrock-docs-452654868747`, Codespaces: <https://codespaces.new/sergipc22/taller-bedrock>.

> Los nombres de botones de la consola están confirmados en el ensayo real del 2026-12-14 (`materiales/ensayo-consola.md`) y van en castellano, como los ve el alumno. Las capturas están en `materiales/capturas/consola/` y `materiales/capturas/codespace/`.

---

## 0. Pendiente antes del martes

- [ ] **Caso de soporte de RPM**: ¿concedido? Se pidió Nova Lite >= 200 y Micro/Pro >= 100 (20 / 20 / 25, no ampliables desde Service Quotas). A 2026-12-15 sigue en 20 / 20 / 25: no concedido. Por eso el reparto por filas (impares Lite, pares Micro) se aplica en las dos sesiones.
- [x] **Ensayo de la consola**: hecho el 2026-12-14. Nombres de botones incorporados a este guion y capturas en `materiales/capturas/`.
- [ ] **Prueba de Codespace con las claves del alumno de ensayo**: del clic a la app en menos de 5 min.
- [ ] **`baja --sesion ensayo`** tras los ensayos (revisa el plan antes de confirmar). **Nunca ejecutes `baja` con alumnos de cualquier sesión conectados**: borra KBs y vector buckets de toda la cuenta (ver sección 5).

---

## 1. Preparación

### 1.1 Víspera del martes (lunes 2026-12-14)

| Qué | Comando / acción |
|---|---|
| Alta martes | `uv run python -m aula.alta --sesion martes --alumnos 20` (20 usuarios: 01–15 y 17–19 alumnos, el 16 es tuyo, el 20 es de repuesto) |
| Hojas | `aula/salida/martes/hojas.html` (permisos 0600): imprimir y recortar una por alumno (01–15 y 17–19) y la de repuesto (alumno20). La 16 no se reparte: es tu alumno de reserva para comprobar y proyectar |
| KB de ejemplo | `uv run python -m aula.ejemplo` (idempotente: comprueba y repara) |
| Lista previa | sección 1.3 |

### 1.2 Víspera del miércoles (martes 2026-12-15, por la tarde-noche)

| Qué | Comando / acción |
|---|---|
| Alta miércoles | `uv run python -m aula.alta --sesion miercoles --alumnos 37` (35 alumnos + 2 de reserva: el 36 es tuyo, el 37 de repuesto) |
| Hojas | `aula/salida/miercoles/hojas.html`: imprimir y recortar; no repartas la 36 (tuya) y guarda la 37 de repuesto. Si repites `alta`, escribe `hojas-<timestamp>.html` con todos los alumnos; los que ya tenían claves salen con una página de «Aviso» (sin claves), así que reparte solo las hojas con claves nuevas |
| Lista previa | repetir la sección 1.3 con tu alumno de reserva del miércoles (sobre todo el punto de cuota) |
| Baja martes | `baja --sesion martes` al acabar el martes, antes del alta del miércoles o sin alumnos conectados; **nunca durante la sesión del miércoles** (ver sección 5) |

Notas de `alta`: se puede repetir sin miedo (no regenera claves de quien ya las tiene, solo reaplica la política; si ya existe `hojas.html`, la nueva hoja va a `hojas-<timestamp>.html` con todos los alumnos: los que no tienen credenciales nuevas llevan una página con un «Aviso» en lugar de claves, así que reparte solo las hojas con claves). Crea `taller-<sesion>-alumnoNN`, el grupo y un rol de KB por alumno `taller-bedrock-kb-taller-<sesion>-alumnoNN`. Id de sesión: minúsculas, dígitos y guiones, máx. 30.

### 1.3 Lista de comprobación previa

- [ ] **Región** `eu-central-1` (Fráncfort) en la consola y en los comandos.
- [ ] **Modelos**: acceso a Nova Micro, Lite y Pro (los de `config.yaml` con prefijo `eu.`). Verificado el 2026-12-14: 8 llamadas seguidas por modelo con `eu.amazon.nova-{micro,lite,pro}` como alumno funcionaron; el perfil entre regiones va con la política de alumno, sin acción extra. Prueba una pregunta en el Playground con cada uno.
- [ ] **KB de ejemplo responde** (ID `BNTJBJU5GY`, nombre `taller-ejemplo`):
  ```
  AWS_PROFILE=taller-bedrock aws bedrock-agent-runtime retrieve --knowledge-base-id BNTJBJU5GY --retrieval-query text=fianza --region eu-central-1
  ```
  Debe devolver fragmentos de `normas-aula-informatica.pdf`. Si no: `uv run python -m aula.ejemplo`.
- [ ] **Presupuesto**: AWS Budgets `taller-bedrock` (30 USD/mes, alertas 50/80/100 % a tu correo) activo. Vive en la cuenta de **gestión** (la que tiene AWS Organizations), filtrado a la cuenta hija.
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
- **Reparto por filas, las dos sesiones (cuota 20 RPM por modelo en toda la cuenta):** filas impares Nova Lite, filas pares Nova Micro. Nova Pro solo de forma puntual (25 RPM), una fila cada vez, o tú en el proyector. Es el mismo reparto que se usará luego en `config.yaml`.
- **Martes:** ~20 alumnos; con 20 RPM por modelo no caben todos en uno: reparto por filas desde el principio, como el miércoles.
- **Si dan throttling:** "Es el límite de peticiones por minuto de la cuenta; espera unos segundos y reintenta".
- Dato útil: en la prueba «Probar» de la consola de Bedrock, Nova Lite con el prompt por defecto puede mostrar texto interno tipo `Action: GlobalDataSource.search(...)` antes de la respuesta. La app no lo hace porque controla su propia plantilla de prompt: buen gancho para el bloque de la app.

### 0:50 - 1:05 Qué es un RAG (15 min)
- **Hacer:** diagrama en pizarra: documento -> fragmentos -> embeddings -> búsqueda -> generación con citas.
- **Qué decir:** el modelo no "sabe" tus documentos; se le pasan los fragmentos relevantes en el prompt. Sin respaldo en los documentos debería decir que no lo sabe.
- **mar:** añade tamaño de fragmento y puntuación de recuperación.
- **mié:** quédate en el diagrama y la analogía.

### 1:05 - 1:40 Su Knowledge Base (35 min)
- **Hacer, en la consola (cada alumno con su usuario):**
  1. S3 -> bucket `taller-bedrock-docs-452654868747` -> **su carpeta** `<usuario>/`; subir con «Cargar» sus documentos (o los 3 PDF de `materiales/documentos-ejemplo/`, que se bajan de GitHub: `https://github.com/sergipc22/taller-bedrock/tree/develop/materiales/documentos-ejemplo`).
  2. Bedrock -> «Compilación» -> «Bases de conocimientos». **No** pulsar el botón grande «Crear base de conocimiento administrada»: pulsar la **flecha ▾** de ese botón -> «Base de conocimiento de almacén vectorial no estructurada» (la administrada tardó más de 17 min en sincronizar 3 PDF sin indexar; con S3 Vectors, 6 s). Captura: `consola/05-kb-boton-dividido.png`.
  3. Rol: **«Utilizar un rol de servicio existente»** -> `taller-bedrock-kb-<su usuario>` (captura `consola/06`). La opción por defecto «Crear y utilizar un nuevo rol de servicio» falla: tienen prohibido crear roles. En el desplegable sale también `taller-bedrock-ejemplo-kb`: no es suyo.
  4. En la primera pantalla del asistente, antes de pulsar «Siguiente», bajar a «Etiquetas» -> «Agregar nueva etiqueta»: Clave `propietario`, Valor = **su usuario** (`taller-<sesion>-alumnoNN`, el de la hoja). Sin ella, AWS no deja crear la KB (captura `consola/06b-kb-etiqueta.png`). **Si sale el aviso rojo «explicit deny» al pulsar «Crear base de conocimientos»: recargar la página y empezar el asistente de nuevo**; volver con «Editar» deja el asistente colgado en «La creación … está en curso».
  5. Origen «Amazon S3» -> «Examinar S3»: **su carpeta** `s3://taller-bedrock-docs-452654868747/<usuario>/` (capturas `consola/07-08`). Si eligen el bucket entero, la sincronización falla (su rol solo lista su carpeta).
  6. Embeddings: «Titan Embeddings G2 - Text v2.0» (en el resumen sale como Titan Text Embeddings v2). Almacén vectorial: «Creación rápida de un nuevo almacén de vectores» -> **«Amazon S3 Vectors - nuevo»**; OpenSearch sale el primero y es de pago por horas (capturas `consola/09-11`).
  7. «Sincronizar» (marcar antes la casilla del origen de datos) y «Probar» en la consola (capturas `consola/13-19`).
- **Sincronización escalonada por filas** (límite de cuenta: 5 sincronizaciones simultáneas y `StartIngestionJob` a 0,1/s, no ampliables). Una sincronización de 3 PDF tarda ~6 s.
  - Orden: fila 1, fila 2, ... de delante atrás; filas de ~5 alumnos.
  - Una fila cada ~60 s (si una sincronización tarda más de ~50 s, por documentos grandes, haz pausa entre filas para que no corran más de 5 a la vez); dentro de la fila, uno cada ~10 s, de izquierda a derecha, contando en voz alta ("ahora tú").
  - mar: 3 filas, unos 3 min. mié: 7 filas, unos 7 min; mientras espera su fila, cada alumno repasa la configuración.
  - **Frase exacta para el error de límite** (ThrottlingException, "Too many requests" o ConflictException al pulsar «Sincronizar»): **«Espera 30 segundos y vuelve a pulsar Sincronizar; no pulses varias veces»**.
- **Qué decir:** la sincronización trocea, calcula embeddings y los guarda en S3 Vectors. Qué está aislado: sus documentos en S3 y su KB, por la etiqueta `propietario` (otro alumno no puede consultarla, sincronizarla, cambiarla ni borrarla, tampoco desde la app); los datos de vectores no los toca ningún alumno. Qué no: los nombres de las KB y de las carpetas se ven en las listas (la raíz del bucket lista nombres de carpetas, no su contenido). Riesgo aceptado: los nombres de vector buckets e índices se pueden listar (la consola lo necesita), así que un alumno podría crear una KB propia sobre el índice de otro y leer o ensuciar sus fragmentos. Se asume; si ocurre, se borra esa KB y el afectado vuelve a sincronizar.
- **Plan B si la KB falla:** ver sección 4 (KB de ejemplo).

### 1:40 - 1:50 Descanso (10 min)
- Aprovecha para ver quién no tiene KB lista o Codespace funcionando y reasígnalos (parejas / KB de ejemplo).

### 1:50 - 2:30 Su app (40 min)
- **Hacer:**
  0. **El Codespace se para solo a los 30 minutos sin actividad**: lo abrieron hacia el minuto 5 y vuelven a él a las 1:50, así que casi todos lo encontrarán parado. Diles: «Si pone que el Codespace está parado, pulsa «Restart codespace» y espera; tu `.env` y tu `config.yaml` siguen ahí. Después, `./arrancar`».
  1. Codespace abierto -> `./arrancar` (crea `.env`) -> pegar AccessKey y Secret de la hoja (sin comillas ni espacios) -> `./arrancar` otra vez -> pestaña "Asistente" (puerto 8080).
  2. Editar `config.yaml` (no hace falta reiniciar; recargar la página): `knowledge_base_id` (10 caracteres), nombre, color, emoji, bienvenida, prompt, preguntas de ejemplo.
  3. **Modelo por filas (las dos sesiones)**: impares `eu.amazon.nova-lite-v1:0`, pares `eu.amazon.nova-micro-v1:0` (editar `bedrock.modelo`).
  4. Experimentos guiados: 1 frente a 10 `fragmentos`; prompt estricto frente a laxo; pregunta fuera de tema ("¿Quién ganó el Mundial de 2010?" debe marcarse "sin respaldo"); cambio de modelo; panel "Qué se ha enviado a Bedrock".
  5. Recorrido por `app/`.
- **Qué decir:** las claves están solo en el backend (`.env`); el navegador nunca las ve. La app responde en ~1,5 s.
- **mié (DAW/DAM):** el recorrido se centra en la arquitectura navegador -> backend FastAPI -> Bedrock y en por qué las claves no van en el navegador.
- **mar (IA y Big Data):** más tiempo en experimentos (tamaño/número de fragmentos, puntuación de los recuperados, comparación de modelos por coste y latencia); el recorrido entra en `backend/taller/bedrock.py` y la llamada a `RetrieveAndGenerate`.
- **Preguntas de prueba** con los PDF de ejemplo: ¿Cuánto es la fianza del portátil? ¿Cuántos libros puede llevarse un alumno de FP? ¿Qué hace la carta de lluvia?

### 2:30 - 2:50 Prueba cruzada (20 min)
- **Hacer:** en la pestaña "Puertos" del Codespace: clic derecho en la fila «Asistente (8080)» -> «Visibilidad del puerto» -> **«Public»** (captura `codespace/16`); compartir la «Dirección reenviada» con un compañero. Intentan que el asistente del otro se invente cosas.
- **Qué decir:** un puerto público expone el chat a cualquiera con la URL, y gasta tu cuota. Ciérralo («Private») al terminar.
- Ojo: si un asistente de otro usa su modelo, el límite RPM es del modelo en toda la cuenta, no del alumno.

### 2:50 - 3:00 Cierre (10 min)
- **Qué decir:** qué hemos montado (Playground -> KB -> app), cuánto ha costado (sección 5), agentes como siguiente paso. **mar:** qué se hace en IA y Big Data (evaluación de RAG, chunking, métricas). **mié:** cómo integrarlo en una app web.
- Pide que cierren sesión de la consola y paren el Codespace.

---

## 3. Qué cambia de un grupo a otro (resumen)

| Bloque | Martes (IA y Big Data, ~20) | Miércoles (DAW/DAM, ~35) |
|---|---|---|
| Intro | Corta | Visual, analogías, sin matemáticas |
| Playground | Filas impares Lite, pares Micro; Pro solo puntual | Filas impares Lite, pares Micro; Pro solo puntual |
| Sincronización KB | 3 filas, ~3 min | 7 filas, ~7 min |
| App | Experimentos de fragmentos, puntuación, coste/latencia | Arquitectura y claves en backend |
| Cierre | Qué se hace en IA y Big Data | Integración en apps |

---

## 4. Planes B

| Problema | Qué haces |
|---|---|
| **KB que no se crea o no sincroniza** | KB de ejemplo, ID **`BNTJBJU5GY`**. El alumno abre `config.yaml` y cambia **solo** `bedrock.knowledge_base_id: "BNTJBJU5GY"` (sustituye `PONAQUITUID`). Recarga la página del asistente. Sigue con la app: nombre, color, prompt, preguntas con los 3 PDF de ejemplo. |
| **Codespace que no arranca** o cuota agotada | Trabaja en pareja con quien lo tenga. No hay app compartida. Si es cuota, avisa al alumno de que es la cuota gratuita mensual de GitHub. |
| **Modelo sin acceso o con throttling** | En `config.yaml` comenta el modelo actual y descomenta una alternativa: `eu.amazon.nova-micro-v1:0` (más barato y rápido, respuestas más simples) o `eu.amazon.nova-pro-v1:0` (más capaz, más caro y lento). Recarga. |
| **Throttling general** (20 RPM por modelo, las dos sesiones) | Reparto por filas: impares Lite, pares Micro. Pide pausas de unos segundos entre preguntas. |
| **Cuota agotada o AWS caído** | Cuota agotada: que todos paren 1 min y proyecta tú con tu Codespace de profesor (alumno de reserva, KB de ejemplo). AWS caído: sigue con el diagrama de RAG y el recorrido por `app/` sin llamadas. |
| **Credenciales de un alumno rotas** | Dale la hoja del alumno de repuesto (20 el martes, 37 el miércoles). |

---

## 5. Cierre y limpieza

### Coste real
- Estimación orientativa por sesión: de céntimos a pocos dólares (Nova Lite/Micro, embeddings Titan y S3 Vectors son baratos).
- **Dónde mirarlo:** cuenta de **gestión** (la que tiene AWS Organizations) -> Billing -> Cost Explorer, filtrando por la cuenta vinculada `452654868747`. Llega con **hasta 24 h de retraso**: dile a los alumnos una cifra aproximada y confirma al día siguiente.
- Alertas: AWS Budgets `taller-bedrock` (30 USD/mes, 50/80/100 %) a tu correo.

### Baja
```
uv run python -m aula.baja --sesion martes
```
- **Nunca ejecutes `baja` con alumnos de cualquier sesión conectados.** Solo usuarios, roles de KB, grupo y objetos de S3 son por sesión; las KBs y los vector buckets se borran de **toda la cuenta** (todos los que no llevan la etiqueta `taller=permanente`, salvo el vector bucket de ejemplo), también los de la otra sesión. Cada intento fallido de crear la KB (sin la etiqueta `propietario`) deja un vector bucket `bedrock-knowledge-base-*` vacío; `baja` los borra.
- Muestra el plan (KBs, fuentes de datos, vector buckets/índices, documentos, usuarios, claves, roles de KB y grupo) y pide confirmación (escribes `BORRAR`). Léelo antes de confirmar.
- **Nunca toca:** la KB de ejemplo (`BNTJBJU5GY`), su rol `taller-bedrock-ejemplo-kb`, su vector bucket `taller-ejemplo-vectores`, lo etiquetado como permanente ni el bucket de documentos. Usuarios, grupo, roles de KB y objetos de otra sesión tampoco se tocan (las KB y los vector buckets sí, ver arriba).
- Si no puede borrar algo, lo informa: **vuelve a ejecutar `baja` antes de limpiar a mano** (solo borra lo que queda).
- `baja --sesion martes` al acabar el martes (antes del alta del miércoles o sin nadie conectado); `baja --sesion miercoles` al acabar el miércoles; `baja --sesion ensayo` pendiente (sección 0).
- Las hojas impresas contienen claves: tritura las que sobren.

---

## 6. Referencia rápida de errores

### Mensajes de la app (literales, `app/backend/taller/errors.py`)

| Lo que ve el alumno | Causa | Solución |
|---|---|---|
| "Las credenciales de AWS no son válidas o han caducado: vuelve a copiarlas en el fichero .env y ejecuta ./arrancar otra vez." | Claves mal copiadas, con comillas/espacios, o desactivadas | Recopiar de la hoja sin comillas ni espacios; volver a ejecutar `./arrancar` (las claves se leen solo al arrancar). Si persiste: borra la clave de acceso de ese alumno (consola IAM, o `AWS_PROFILE=taller-bedrock aws iam delete-access-key --user-name taller-<sesion>-alumnoNN --access-key-id …`) y repite `alta`: escribe un `hojas-<timestamp>.html` con todos los alumnos (reparte solo la hoja con la clave nueva); o dale la hoja del alumno de repuesto |
| "Tu usuario de AWS no tiene permiso para esta operación: pide al profesor que revise tus permisos." | KB de otro alumno, modelo no permitido o política sin aplicar (viene de RetrieveAndGenerate o del modelo) | Mirar la acción en el detalle; que use su propia KB y los modelos Nova; repite `alta` para reaplicar la política |
| "Hay mucha gente preguntando a la vez: espera unos segundos y vuelve a intentarlo" (aviso con reloj y sin más texto debajo; el backend manda «AWS está limitando las peticiones…», pero la app muestra solo este) | Throttling por RPM del modelo | Esperar; reparto Lite/Micro por filas; modelo alternativo (sección 4) |
| "No se encuentra la base de conocimiento: revisa «knowledge_base_id» en config.yaml." | ID mal copiado o la KB no existe | 10 caracteres, mayúsculas y cifras, sin espacios; plan B `BNTJBJU5GY` |
| "El modelo no es válido o no está disponible: revisa «modelo» en config.yaml." | Modelo mal escrito o sin acceso | Usar `eu.amazon.nova-lite-v1:0` (con prefijo `eu.`) |
| "AWS ha devuelto un error inesperado: copia el detalle y consúltalo con el profesor." | Otro error de AWS | Que copie el detalle y mírala |
| Error de configuración con el valor que falla | `config.yaml` mal | Revisar `knowledge_base_id` y la sangría (espacios) del YAML |

### Otros síntomas (no son mensajes de la app)

| Síntoma | Causa | Solución |
|---|---|---|
| `./arrancar` dice que falta una clave | `.env` vacío o con `PEGA_AQUI...` | Pegar las claves después de `=`, sin comillas ni espacios |
| No abre el navegador o puerto ocupado | Otro `./arrancar` en marcha | Pestaña "Puertos", abrir 8080; `Ctrl+C` al otro |
| Al crear la KB sale «User: arn:aws:iam::…:user/taller-…-alumnoNN is not authorized to perform: bedrock:CreateKnowledgeBase on resource: …knowledge-base/* with an explicit deny in an identity-based policy» | Falta la etiqueta `propietario` o su usuario está mal escrito | Recargar la página, empezar el asistente de nuevo y poner la etiqueta `propietario` = su usuario (no usar «Editar») |
| Al crear la KB falla el rol | Dejó «Crear y utilizar un nuevo rol de servicio» | «Utilizar un rol de servicio existente» -> `taller-bedrock-kb-<su usuario>` |
| La sincronización acaba en error de acceso (AccessDenied / ListBucket) en los detalles | Eligió el bucket entero | Origen S3 = su carpeta `<usuario>/` |
| "Too many requests" / ConflictException al pulsar «Sincronizar» | Límite de sincronizaciones de la cuenta | **«Espera 30 segundos y vuelve a pulsar Sincronizar; no pulses varias veces»** |
| Sale «Base de conocimientos administrada» | Opción más lenta | No elegirla; flecha ▾ -> almacén vectorial no estructurada, y S3 Vectors |
| Respuesta "sin respaldo" | Los documentos no cubren la pregunta | Es lo esperado; probar con una pregunta de los documentos |
| El asistente de un compañero no abre | Puerto no público | «Visibilidad del puerto» -> «Public» |
