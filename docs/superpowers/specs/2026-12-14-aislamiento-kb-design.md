# Aislamiento de las KB y los vectores entre alumnos — diseño

Fecha: 2026-12-14. Origen: hallazgo F1 del escaneo de seguridad develop → main
(`CLAUDE-SECURITY-20261214-162219`).

## Intención

La política del alumno (`aula/policy.py`, `BedrockYVectores`) concede `bedrock:*` y
`s3vectors:*` sobre `*`. Cualquier alumno puede consultar, modificar o borrar la KB de
otro y leer o borrar sus vectores. El guion del profesor afirma lo contrario («solo ven
lo suyo»). Queremos que cada alumno solo pueda tocar su KB, sin quitarle el ejercicio
de crearla en la consola.

## Objetivos

- Un alumno no puede hacer Retrieve, Get, Update, Delete, CreateDataSource, ingestas ni
  operaciones de documentos sobre una KB que no sea suya.
- La KB de ejemplo (`taller=permanente`) sigue siendo consultable por todos (plan B).
- Un alumno no puede leer, escribir ni borrar vectores ni índices de ningún vector
  bucket; esos datos los maneja el rol de su KB.
- El guion y la guía dicen la verdad sobre el aislamiento.

## No objetivos

- Ocultar la lista de KB o de vector buckets (los nombres se ven; no es dato sensible).
- Cerrar el caso rebuscado de que un alumno cree su propia KB apuntando al índice de
  otro (su rol de KB tiene `s3vectors:*` sobre `bucket/*`, porque «Quick create» pone
  nombres automáticos). Se documenta como riesgo aceptado.

## Antiobjetivos

- Que el asistente de la consola deje de funcionar el día de clase.
- Que un error de etiqueta deje a un alumno sin KB sin entender por qué.

## Enfoques considerados

1. **Etiqueta de dueño en la KB y datos de vectores vedados** (elegido por Sergi).
2. Solo corregir la documentación y aceptar el riesgo (spec §6.4 original).
3. Que `alta` cree la KB de cada alumno: aísla, pero quita el paso de crearla.

## Diseño

Etiqueta `propietario` con valor el usuario IAM del alumno (`taller-<sesion>-alumnoNN`),
que viene en su hoja de alta. Nuevas sentencias Deny en `student_policy`:

- **ExigirPropietario**: Deny `bedrock:CreateKnowledgeBase` si
  `aws:RequestTag/propietario` no es `${aws:username}` (StringNotEquals: una etiqueta
  ausente también deniega). El alumno se entera al pulsar «Crear».
- **SoloSuKB**: Deny de las acciones de KB con `aws:ResourceTag` (Retrieve, Get*,
  List* de data sources e ingestas, Update*, Delete*, CreateDataSource,
  Start/StopIngestionJob, *KnowledgeBaseDocuments, Tag/UntagResource) cuando
  `aws:ResourceTag/propietario` ≠ `${aws:username}` **y**
  `aws:ResourceTag/taller` ≠ `permanente`. Las escrituras sobre la KB de ejemplo siguen
  vedadas por `ProtegerPermanentes`.
- **EtiquetaPropietarioFija**: Deny de `bedrock:UntagResource` (y de `TagResource` si
  el ensayo lo permite sin romper la creación) cuando `aws:TagKeys` contiene
  `propietario`: nadie se cambia de dueño.
- **SinDatosDeVectores**: Deny de `s3vectors:GetVectors`, `QueryVectors`,
  `ListVectors`, `PutVectors`, `DeleteVectors`, `DeleteIndex`, `DeleteVectorBucket`,
  `PutVectorBucketPolicy`, `DeleteVectorBucketPolicy` sobre `*`.

Documentación: paso nuevo en la guía del alumno (añadir la etiqueta en el asistente),
guion corregido (qué está aislado y qué no), mensaje de error de `errors.py` revisado si
el ensayo muestra un texto nuevo.

## Incógnitas que resuelve el ensayo (antes del plan)

Con `alta --sesion ensayo` y la política nueva, en la consola y por API:

1. ¿El asistente de KB tiene campo de etiquetas, y la creación con etiqueta pasa la
   dependencia de `bedrock:TagResource`?
2. ¿«Quick create» del vector store funciona sin las acciones de datos de vectores?
3. ¿Sincronizar y «Probar» funcionan con la KB propia?
4. ¿`RetrieveAndGenerate` sobre una KB ajena se deniega (Bedrock comprueba `Retrieve`)?
   Si no, se documenta como riesgo residual (lectura de documentos del taller).
5. ¿Se deniega Retrieve, Delete y la sincronización sobre la KB de otro alumno, y se
   permite Retrieve sobre la KB de ejemplo?

Si 1 o 2 fallan y no hay arreglo seguro antes del martes, el martes se da con la
política actual y el guion corregido (enfoque 2), y el enfoque 1 entra el miércoles.

## Para el implementador

Nombres de Sid, orden de sentencias y forma de los tests de `tests/aula/test_policy.py`.
La política debe seguir por debajo de 5120 caracteres (test existente).
