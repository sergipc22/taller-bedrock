# Aislamiento de las KB entre alumnos — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que cada alumno solo pueda usar, cambiar o borrar su propia Knowledge Base (por la etiqueta `propietario`) y que nadie maneje directamente los datos de vectores, con la guía y el guion contándolo bien.

**Architecture:** Cinco sentencias Deny nuevas o ampliadas en `student_policy` (`aula/policy.py`), verificadas ya en AWS con una versión de prueba. La guía del alumno añade el paso de la etiqueta en el asistente; el guion corrige la afirmación falsa de aislamiento. Al final, el controlador reaplica la política al grupo de ensayo y repite las sondas.

**Tech Stack:** Python 3.12 + pytest (uv), IAM JSON; guía: Python (`contenido.py` → `guia.json`), Node (`docx`), Chrome headless para el PDF.

**Spec:** `docs/superpowers/specs/2026-12-14-aislamiento-kb-design.md` (con los resultados del ensayo).

## Global Constraints

- Idioma de código, comentarios, tests, documentos y commits: castellano. Conventional Commits; cada commit termina con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Clave de la etiqueta de dueño: `propietario`. Valor: el usuario IAM del alumno (`${aws:username}`, p. ej. `taller-martes-alumno07`).
- La política del alumno, serializada con `separators=(",", ":")`, debe quedar por debajo de 5120 caracteres (test existente `test_policy_is_valid_json_under_5120_chars`).
- Los tests no llaman a AWS. Nada de credenciales, claves ni contenido de `aula/salida/` en commits, logs o informes.
- No tocar AWS desde los subagentes. La reaplicación en AWS (Tarea 3) la hace el controlador con confirmación de Sergi.
- Nombres de botones de la consola, tal como salen en castellano: «Etiquetas», «Agregar nueva etiqueta», «Clave», «Valor - opcional», «Crear base de conocimientos», «Editar».
- Aviso real de la consola sin etiqueta (citarlo así, abreviando el ARN): «User: arn:aws:iam::…:user/taller-…-alumnoNN is not authorized to perform: bedrock:CreateKnowledgeBase on resource: …knowledge-base/* with an explicit deny in an identity-based policy».

## Review Focus

1. Un Deny con comodín que alcance `bedrock:CreateKnowledgeBase`, `bedrock:ListKnowledgeBases` u otra acción sin recurso de KB: como `aws:ResourceTag` falta, `StringNotEquals` la denegaría a todos y el asistente dejaría de funcionar. Test con `fnmatch` en la Tarea 1.
2. Un Deny de vectores que alcance lo que necesita «Quick create» y la consola (`CreateVectorBucket`, `CreateIndex`, `GetIndex`, `GetVectorBucket`, `ListIndexes`, `ListVectorBuckets`). Test en la Tarea 1.
3. La KB de ejemplo debe seguir consultable: la exención `taller=permanente` va en el mismo bloque de condiciones que la de dueño (las claves se combinan con «y»). Test en la Tarea 1.
4. Un alumno que escribe su usuario con otra capitalización en la etiqueta: se compara sin distinguir mayúsculas (`StringNotEqualsIgnoreCase`). Test en la Tarea 1.
5. Un alumno que tras el aviso vuelve con «Editar»: el asistente se cuelga. La guía y el guion dicen recargar y empezar de nuevo. Comprobado en la revisión de la Tarea 2.

---

### Task 1: Política del alumno con aislamiento por `propietario`

**Files:**
- Modify: `aula/naming.py` (constante nueva)
- Modify: `aula/policy.py` (`student_policy`)
- Test: `tests/aula/test_policy.py`

**Interfaces:**
- Produces: `aula.naming.OWNER_TAG_KEY = "propietario"`. Sids nuevos en `student_policy`: `ExigirPropietario`, `SoloSuKB`, `EtiquetarSoloLoSuyo`, `PropietarioFijo`, `SinDatosDeVectores`, insertados justo después de `EtiquetaTallerReservada` y antes de `ProtegerVectoresEjemplo`, en ese orden.

Contenido exacto de cada sentencia (todas `"Effect": "Deny"`, `"Resource": "*"`; `T` = `OWNER_TAG_KEY`; `tag_key, tag_value = PERMANENT_TAG`):

| Sid | Action | Condition |
|---|---|---|
| `ExigirPropietario` | `["bedrock:CreateKnowledgeBase"]` | `{"StringNotEqualsIgnoreCase": {"aws:RequestTag/T": "${aws:username}"}}` |
| `SoloSuKB` | `["bedrock:Retrieve", "bedrock:GetKnowledgeBase", "bedrock:UpdateKnowledgeBase", "bedrock:DeleteKnowledgeBase", "bedrock:CreateDataSource", "bedrock:GetDataSource", "bedrock:UpdateDataSource", "bedrock:DeleteDataSource", "bedrock:ListDataSources", "bedrock:StartIngestionJob", "bedrock:StopIngestionJob", "bedrock:GetIngestionJob", "bedrock:ListIngestionJobs", "bedrock:*KnowledgeBaseDocuments"]` | `{"StringNotEqualsIgnoreCase": {"aws:ResourceTag/T": "${aws:username}"}, "StringNotEquals": {f"aws:ResourceTag/{tag_key}": tag_value}}` |
| `EtiquetarSoloLoSuyo` | `["bedrock:TagResource", "bedrock:UntagResource"]` | `{"StringNotEqualsIgnoreCase": {"aws:ResourceTag/T": "${aws:username}"}, "Null": {"aws:ResourceTag/T": "false"}}` |
| `PropietarioFijo` | `["bedrock:UntagResource"]` | `{"ForAnyValue:StringEqualsIgnoreCase": {"aws:TagKeys": ["T"]}}` |
| `SinDatosDeVectores` | `["s3vectors:GetVectors", "s3vectors:QueryVectors", "s3vectors:ListVectors", "s3vectors:PutVectors", "s3vectors:DeleteVectors", "s3vectors:DeleteIndex", "s3vectors:DeleteVectorBucket", "s3vectors:PutVectorBucketPolicy", "s3vectors:DeleteVectorBucketPolicy"]` | sin `Condition` |

Además, `ProtegerPermanentes` añade `"bedrock:TagResource"` al final de su lista de acciones.

Cada sentencia lleva un comentario de una línea con el porqué (la del `Null`: al crear la KB, Bedrock autoriza también `TagResource` sobre un recurso aún sin etiquetas; sin `Null` la creación se denegaría — comprobado en el ensayo del 2026-12-14). El comentario de `BedrockYVectores` ya no dice que lo protegen solo los Deny de permanentes: menciona el aislamiento por `propietario`.

- [ ] **Step 1: Escribir los tests que fallan** en `tests/aula/test_policy.py`, usando el helper `_sid` existente:
  - `test_exigir_propietario_al_crear`: la sentencia `ExigirPropietario` es exactamente la de la tabla.
  - `test_solo_su_kb_exime_la_kb_de_ejemplo`: `SoloSuKB` es exactamente la de la tabla; en particular `Condition["StringNotEquals"] == {"aws:ResourceTag/taller": "permanente"}` y `Condition["StringNotEqualsIgnoreCase"] == {"aws:ResourceTag/propietario": "${aws:username}"}`.
  - `test_etiquetar_solo_lo_suyo`: exacta según la tabla, con `"Null": {"aws:ResourceTag/propietario": "false"}`.
  - `test_propietario_fijo`: exacta según la tabla.
  - `test_sin_datos_de_vectores`: exacta según la tabla y sin `Condition`.
  - `test_ningun_deny_sin_condicion_de_recurso_bloquea_crear_o_listar_kb`: para cada Deny cuya condición use `aws:ResourceTag/propietario` o `aws:RequestTag/propietario`, ninguna de sus acciones casa (con `fnmatch.fnmatchcase`) con `bedrock:ListKnowledgeBases`; y la única que casa con `bedrock:CreateKnowledgeBase` es `ExigirPropietario`.
  - `test_consola_puede_crear_almacen_vectorial`: ningún Deny sin `Condition` y con `Resource == "*"` tiene una acción que case con `s3vectors:CreateVectorBucket`, `s3vectors:CreateIndex`, `s3vectors:GetIndex`, `s3vectors:GetVectorBucket`, `s3vectors:ListIndexes` o `s3vectors:ListVectorBuckets`.
  - `test_protects_permanent_resources_by_tag`: actualizar la lista esperada añadiendo `"bedrock:TagResource"` al final.
  - `test_owner_tag_key`: `OWNER_TAG_KEY == "propietario"`.

- [ ] **Step 2: Ejecutar y ver que fallan**
  Run: `uv run pytest tests/aula/test_policy.py -q`
  Expected: FAIL en los tests nuevos (`StopIteration` / `ImportError`) y en `test_protects_permanent_resources_by_tag`.

- [ ] **Step 3: Implementar** `OWNER_TAG_KEY` en `aula/naming.py` y las sentencias en `aula/policy.py` según la tabla.

- [ ] **Step 4: Ejecutar toda la suite**
  Run: `uv run pytest -q`
  Expected: todo PASS, incluido `test_policy_is_valid_json_under_5120_chars`. Anotar en el informe el tamaño compacto de la política (`len(json.dumps(student_policy("452654868747"), separators=(",", ":")))`).

- [ ] **Step 5: Diagnósticos y commit**
  Sin diagnósticos nuevos de pyright en los ficheros tocados.
  ```bash
  git add aula/naming.py aula/policy.py tests/aula/test_policy.py
  git commit -m "fix: cada alumno solo puede usar su propia Knowledge Base (etiqueta propietario)"
  ```

---

### Task 2: Guía del alumno, guion y documentación del aislamiento

**Files:**
- Create: `materiales/fuentes-guia/` con `contenido.py`, `estilo.js`, `html.js`, `logo_ies.png`, `img/` y un `README.md` de 10 líneas con los comandos de compilación (copiados de `/tmp/claude-1000/s/651921404195/scratchpad/guia/`, **sin** `node_modules`, `guia.json`, `guia.html`, PNG de pruebas ni `.out`)
- Create: `materiales/capturas/consola/06b-kb-etiqueta.png` y `materiales/fuentes-guia/img/c-kb-etiqueta.png`
- Modify: `materiales/fuentes-guia/contenido.py`, `materiales/guia-alumno.docx`, `materiales/guia-alumno.pdf`
- Modify: `materiales/guion-profesor.md`
- Modify: `docs/superpowers/specs/2026-12-10-taller-bedrock-design.md` (§6.4, una línea)

**Interfaces:**
- Consumes: la clave `propietario` (Tarea 1) y los hechos del ensayo (spec, «Resultados del ensayo»).
- Captura de origen: `/tmp/claude-1000/s/651921404195/scratchpad/w6.png` (2792×1538, consola a 1396 px CSS). Recortar la tarjeta «Etiquetas» (cabecera, texto, Clave `propietario`, Valor `taller-ensayo-alumno01`, «Agregar nueva etiqueta»); en coordenadas del PNG, aprox. x 1170-2720, y 560-1050. Sin el desplegable de sugerencias si se puede recortar fuera; si no, se acepta.

Compilación de la guía (desde `materiales/fuentes-guia/`, con el `node_modules` del scratchpad vía `NODE_PATH=/tmp/claude-1000/s/651921404195/scratchpad/guia/node_modules`):
`python3 contenido.py` → `guia.json`; `node estilo.js guia.json ../guia-alumno.docx`; `node html.js` → `guia.html`; `google-chrome --headless --no-pdf-header-footer --print-to-pdf=../guia-alumno.pdf guia.html`. `guia.json` y `guia.html` no se commitean (añadirlos a un `.gitignore` en esa carpeta). Si `estilo.js` o `html.js` esperan otros argumentos, leer su final y usar los que piden.

- [ ] **Step 1: Copiar las fuentes al repo y compilar sin cambios.** El PDF resultante debe tener las mismas páginas (18) que el actual; si difiere, anotar por qué en el informe antes de seguir.

- [ ] **Step 2: Recortar la captura** a los dos destinos de arriba.

- [ ] **Step 3: Editar `contenido.py`**, apartado «Crea la Knowledge Base»:
  - El paso «Origen de datos: elige **Amazon S3** y pulsa «Siguiente».» queda en «Origen de datos: elige **Amazon S3**. Todavía no pulses «Siguiente».»
  - Paso nuevo justo después: baja hasta «Etiquetas», pulsa «Agregar nueva etiqueta» y escribe Clave `propietario` y Valor `<tu-usuario>`, tal como está en la hoja. Luego pulsa «Siguiente». Imagen `c-kb-etiqueta.png` (ancho 560) con pie que diga que sin esa etiqueta AWS no te deja crear la Knowledge Base.
  - `warn` a continuación: sin la etiqueta (o con el usuario mal escrito), al pulsar «Crear base de conocimientos» sale un aviso rojo que termina en «with an explicit deny in an identity-based policy». **Recarga la página y empieza el asistente de nuevo**; no vuelvas con «Editar», porque se queda colgado en «La creación … está en curso».
  - El «¿Lo tienes?» del apartado añade: «…con la etiqueta `propietario` y tu usuario».
  - En la lista de problemas frecuentes (cerca de «Al crear la Knowledge Base falla el rol»), un punto nuevo con el aviso y la solución.
  - Donde la guía hable de lo que se ve de otros alumnos (busca «otros alumnos»), añadir que las Knowledge Bases de otros aparecen en la lista, pero no se pueden abrir, consultar ni borrar.

- [ ] **Step 4: Compilar docx y PDF** y revisar las páginas cambiadas del PDF como imagen (p. ej. `pdftoppm -f N -l M -r 70 -png`), comprobando que la captura nueva se lee y que no hay saltos raros. Anotar el número de páginas.

- [ ] **Step 5: Editar `materiales/guion-profesor.md`:**
  - Bloque «Hacer, en la consola», entre los pasos 3 y 4: paso nuevo con la etiqueta `propietario` = su usuario (captura `consola/06b-kb-etiqueta.png`), y la regla de recargar y empezar de nuevo tras el aviso.
  - La frase «La consola no tiene permisos de más: solo ven lo suyo (la raíz del bucket lista nombres de carpetas, no su contenido).» pasa a decir qué está aislado (sus documentos en S3; su KB, por la etiqueta: otro alumno no puede consultarla, sincronizarla, cambiarla ni borrarla, tampoco desde la app; los datos de vectores no los toca ningún alumno) y qué no (los nombres de KB y de carpetas se ven en las listas).
  - Referencia rápida de errores: fila nueva con el aviso de `CreateKnowledgeBase … explicit deny` → falta la etiqueta `propietario` o el usuario está mal escrito → recargar, empezar el asistente de nuevo y poner la etiqueta.
  - En la nota de `baja` sobre lo que se borra de toda la cuenta: cada intento fallido de crear la KB deja un vector bucket `bedrock-knowledge-base-*` vacío; `baja` los borra.
  - Riesgo aceptado, una frase en la sección de permisos o de `baja`: un alumno podría crear una KB propia apuntando al índice de otro, si conoce su ARN; es rebuscado y se asume.
  - `grep -n "solo ven lo suyo\|aislad\|de otro" materiales/ README.md` no debe dejar afirmaciones falsas sobre el aislamiento.

- [ ] **Step 6: Spec original, §6.4**, tras el párrafo «Donde Bedrock o S3 Vectors no permitan acotar…», una línea: «Actualización 2026-12-14: las Knowledge Bases se aíslan por la etiqueta `propietario` y los datos de vectores quedan vedados al alumno; ver `2026-12-14-aislamiento-kb-design.md`.»

- [ ] **Step 7: Commit**
  ```bash
  git add materiales/fuentes-guia materiales/capturas/consola/06b-kb-etiqueta.png materiales/guia-alumno.docx materiales/guia-alumno.pdf materiales/guion-profesor.md docs/superpowers/specs/2026-12-10-taller-bedrock-design.md
  git commit -m "docs: la guía y el guion explican la etiqueta propietario y qué está aislado"
  ```

---

### Task 3 (controlador, no subagente): verificación en AWS

- [ ] Con confirmación de Sergi: `uv run python -m aula.alta --sesion ensayo --alumnos 2` reaplica la política final al grupo de ensayo (no crea credenciales nuevas: los usuarios ya existen).
- [ ] Repetir las sondas del scratchpad (`sonda.py` como `alumno02`, con y sin el ID de la KB de `alumno01`) y comprobar el mismo resultado que en el ensayo: crear sin etiqueta o con etiqueta ajena denegado; con la propia pasa IAM; todo sobre la KB ajena denegado, incluido RetrieveAndGenerate; KB de ejemplo consultable; QueryVectors denegado. Además, crear con la etiqueta en mayúsculas (`TALLER-ENSAYO-ALUMNO02`) pasa IAM.
- [ ] Con confirmación de Sergi: `baja --sesion ensayo`, enseñándole antes el plan.
