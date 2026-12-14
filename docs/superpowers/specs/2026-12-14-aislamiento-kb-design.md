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
  `aws:RequestTag/propietario` no es `${aws:username}` (StringNotEqualsIgnoreCase: una
  etiqueta ausente también deniega; las mayúsculas no cuentan, para perdonar erratas).
  El alumno se entera al pulsar «Crear».
- **SoloSuKB**: Deny de las acciones de KB con `aws:ResourceTag` (Retrieve, Get*,
  List* de data sources e ingestas, Update*, Delete*, CreateDataSource,
  Start/StopIngestionJob, *KnowledgeBaseDocuments, Tag/UntagResource) cuando
  `aws:ResourceTag/propietario` ≠ `${aws:username}` (sin distinguir mayúsculas) **y**
  `aws:ResourceTag/taller` ≠ `permanente`. Las escrituras sobre la KB de ejemplo siguen
  vedadas por `ProtegerPermanentes`.
- **EtiquetarSoloLoSuyo**: Deny de `bedrock:TagResource` y `bedrock:UntagResource`
  cuando el recurso tiene `propietario` (`Null` = false) y no es `${aws:username}`.
  Con `Null` porque al crear la KB Bedrock autoriza también `TagResource` sobre un
  recurso aún sin etiquetas; sin él, la creación se denegaría.
- **PropietarioFijo**: Deny de `bedrock:UntagResource` cuando `aws:TagKeys` contiene
  `propietario` (sin distinguir mayúsculas): nadie se queda una KB sin dueño.
- `ProtegerPermanentes` añade `bedrock:TagResource`: la KB de ejemplo no tiene
  `propietario` y nadie debe poder ponérselo.
- **SinDatosDeVectores**: Deny de `s3vectors:GetVectors`, `QueryVectors`,
  `ListVectors`, `PutVectors`, `DeleteVectors`, `DeleteIndex`, `DeleteVectorBucket`,
  `PutVectorBucketPolicy`, `DeleteVectorBucketPolicy` sobre `*`.

Documentación: paso nuevo en la guía del alumno (añadir la etiqueta en el asistente),
guion corregido (qué está aislado y qué no), mensaje de error de `errors.py` revisado si
el ensayo muestra un texto nuevo.

## Resultados del ensayo (2026-12-14, `--sesion ensayo`, política de prueba)

Por API (alumno02 contra la KB de alumno01) y en la consola (alumno01, navegador):

1. El asistente tiene el bloque «Etiquetas» → «Agregar nueva etiqueta» en el paso 1
   («Proporcione detalles de la base de conocimientos»). Con `propietario` = usuario,
   la KB se crea; la dependencia de `TagResource` pasa.
2. Sin etiqueta, al pulsar «Crear base de conocimientos» sale el aviso rojo
   «User: arn:aws:iam::…:user/taller-…-alumnoNN is not authorized to perform:
   bedrock:CreateKnowledgeBase on resource: …knowledge-base/* with an explicit deny in
   an identity-based policy».
3. Tras ese error, volver con «Editar», añadir la etiqueta y crear deja el asistente
   colgado en «La creación … está en curso» (no llega a llamar a CreateKnowledgeBase).
   Hay que **empezar el asistente de nuevo** (recargar). Cada intento fallido deja un
   vector bucket `bedrock-knowledge-base-*` huérfano: «Quick create» crea bucket e
   índice antes que la KB. `baja` ya los borra (barre toda la cuenta).
4. «Quick create» con S3 Vectors, sincronizar y «Probar» con Nova Micro funcionan con
   los datos de vectores vedados al alumno.
5. Sobre la KB ajena se deniegan Retrieve, GetKnowledgeBase, ListDataSources,
   Update, Delete, TagResource y UntagResource. **RetrieveAndGenerate también**: Bedrock
   comprueba `bedrock:Retrieve` sobre la KB, así que la app no sirve para leer la KB de
   otro. La KB atacada quedó intacta.
6. La KB de ejemplo sigue consultable (Retrieve, Get, ListDataSources,
   RetrieveAndGenerate). QueryVectors directo al bucket de ejemplo: denegado.
7. Crear con la etiqueta de otro: denegado.

## Documentación que cambia

- Guía del alumno, paso de crear la KB: añadir la etiqueta `propietario` con su usuario
  (lo trae la hoja de alta); si sale el aviso de «explicit deny», recargar y empezar
  el asistente de nuevo, no «Editar».
- Guion del profesor: qué está aislado (KB, datos de vectores) y qué no (nombres en
  las listas; riesgo aceptado de apuntar una KB propia a un índice ajeno); fila nueva
  en la referencia de errores con el aviso del punto 2.
- Hoja de alta: si no muestra ya el usuario de forma copiable, que lo haga (es el
  valor de la etiqueta).

## Para el implementador

Nombres de Sid, orden de sentencias y forma de los tests de `tests/aula/test_policy.py`.
La política debe seguir por debajo de 5120 caracteres (test existente).
