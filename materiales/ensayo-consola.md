# Ensayo en la consola de AWS como alumno

Guion para que un agente con navegador (el navegador de la app de Claude o Claude in Chrome) haga, en la consola de AWS, lo mismo que hará un alumno en el taller, y apunte dónde se atasca. También es el borrador de la parte de consola de la guía del alumno.

## Antes de empezar (lo hace el profesor)

1. Abrir el navegador del agente (el panel de navegador de la app de Claude o Chrome) **sin ninguna sesión de AWS abierta**.
2. Pegar en el chat del agente este documento y, aparte, la URL, el usuario y la contraseña de `aula/salida/ensayo/hojas.html`. Son las del **alumno de ensayo**: permisos mínimos y se borran con `baja`. **Nunca** se le pasan credenciales de administración.
3. Instrucción: «Sigue este guion. Entra en la consola de AWS con las credenciales del alumno de ensayo que te he pegado».
4. Al terminar, cerrar la sesión de AWS en ese navegador.

## Paso 0 · Entrar en la consola (lo hace el agente)

1. Abre la URL de la consola (`https://452654868747.signin.aws.amazon.com/console`). Si pide el tipo de usuario, es un **usuario de IAM** y el ID de cuenta es `452654868747`.
2. Escribe el usuario y la contraseña que te ha pegado el profesor. **No los copies** en el informe ni en ningún otro sitio.
3. Si la consola pide cambiar la contraseña o activar MFA, **para** y avisa al profesor: no debería pasar. 📸

## Reglas para el agente

- Eres un alumno de FP que **nunca ha usado AWS**. Sigue los pasos al pie de la letra y no busques atajos: si un paso no se entiende sin saber AWS, eso es un hueco y se apunta.
- Trabaja **solo en la región Europa (Fráncfort) `eu-central-1`**.
- Tu usuario es `taller-ensayo-alumno01`. Tu carpeta es `taller-ensayo-alumno01/` en el bucket `taller-bedrock-docs-452654868747`, y tu rol de KB es `taller-bedrock-kb-taller-ensayo-alumno01`.
- Las únicas credenciales que escribes son las del Paso 0. **No** aceptes pagos ni suscripciones, **no** cambies la contraseña y **no** toques nada que no esté en este guion. Si la consola pide algo de eso, para y apúntalo.
- Puede que veas en la lista una KB llamada `taller-ejemplo`. Es la del profesor: **no la modifiques ni la borres**.
- Si algo falla, **haz una captura**, copia el mensaje de error **exacto** (sobre todo los `AccessDenied` / «not authorized to perform», que dicen la acción que falta), prueba la alternativa razonable que haría un alumno y sigue con el paso siguiente.
- Haz una captura en cada paso marcado con 📸. Llámalas `NN-descripcion.png` (por ejemplo `05-crear-kb-rol.png`).

## Paso 1 · Comprobar la entrada

1. Comprueba arriba a la derecha que la región es **Europa (Fráncfort)**. Si no, cámbiala. 📸
2. Busca «Bedrock» en la barra de búsqueda y abre **Amazon Bedrock**. 📸

## Paso 2 · Playground: comparar modelos

1. En el menú de la izquierda abre el **Playground** de chat (puede llamarse *Chat / Text playground*).
2. Elige **Amazon Nova Micro**. Si pide un perfil de inferencia, elige el de Europa (`eu.`). 📸
3. Pregunta: «Explica en tres frases qué es una base de conocimiento en IA.». Anota el tiempo de respuesta y los tokens si se muestran.
4. Repite la misma pregunta con **Nova Lite** y con **Nova Pro**. 📸 (una captura con las respuestas comparadas, si la consola deja comparar).
5. Con Nova Lite, cambia la **temperatura** a 1 y repite la pregunta dos veces. Apunta si las respuestas cambian.
6. Pon un **prompt del sistema**: «Responde siempre como un pirata.» y vuelve a preguntar. 📸
7. Apunta si algún modelo aparece como no disponible o pide «solicitar acceso».

## Paso 3 · Ver tus documentos en S3

1. Abre **S3** desde la barra de búsqueda.
2. Entra en el bucket `taller-bedrock-docs-452654868747`. Deberías ver carpetas. Entra en **la tuya**, `taller-ensayo-alumno01/`. Deben estar los 3 PDF. 📸
3. Sube un fichero de texto cualquiera **a tu carpeta** (crea uno local llamado `prueba.txt` con una línea). Comprueba que aparece.
4. Intenta entrar en la carpeta `ejemplo/`. Lo esperado es que **no** puedas ver su contenido. Apunta lo que pasa.
5. Borra `prueba.txt` de tu carpeta.

## Paso 4 · Crear tu Knowledge Base

1. Vuelve a **Amazon Bedrock** → **Knowledge Bases** (en *Build* o *Builder tools*). 📸
2. **Create** → *Knowledge Base with vector store*. Si aparece la opción de *Managed knowledge base*, **no la elijas** (es más lenta) y apunta que existe.
3. Nombre: `kb-consola-alumno01`. 📸
4. **IAM permissions / Service role:** elige **Use an existing service role** y selecciona `taller-bedrock-kb-taller-ensayo-alumno01`. Prueba primero qué pasa con la opción por defecto (*Create and use a new service role*) solo si no tienes más remedio; lo esperado es que falle. 📸
5. **Data source:** Amazon S3. Siguiente.
6. **S3 URI:** pulsa *Browse S3* y elige **tu carpeta** (`s3://taller-bedrock-docs-452654868747/taller-ensayo-alumno01/`), no el bucket entero. 📸 Deja el resto de opciones (parsing, chunking) por defecto y apunta cuáles son.
7. **Embeddings model:** Titan Text Embeddings V2.
8. **Vector store:** *Quick create a new vector store* → **Amazon S3 Vectors**. 📸 Si no aparece S3 Vectors, apunta qué opciones salen y **no** elijas OpenSearch.
9. Revisa y **crea**. Espera a que termine. Anota cuánto tarda. 📸 (pantalla de la KB creada, con su **ID**).

## Paso 5 · Sincronizar y probar

1. En la KB, sección **Data source**, selecciona la fuente y pulsa **Sync**. Anota cuánto tarda y el resultado (documentos añadidos / fallidos). 📸
2. Pulsa **Test** (o *Test knowledge base*). Elige el modelo **Nova Lite** (perfil `eu.`).
3. Pregunta: «¿Cuánto es la fianza del préstamo trimestral de portátiles?». Lo esperado: **20 euros**, con una cita a `normas-aula-informatica.pdf`. 📸
4. Pregunta: «¿Qué hace la carta de lluvia?». Lo esperado: se descartan los pisos de cartón no reforzados. 📸
5. Pregunta: «¿Quién ganó el Mundial de 2010?». Lo esperado: dice que no lo encuentra en los documentos. Apunta si aparece texto raro tipo `Action: GlobalDataSource.search(...)`.
6. Abre los detalles de una cita (*Show source details* o similar) y apunta qué muestra (fragmento, documento, página).
7. Copia el **ID de la KB** (10 caracteres): es lo que el alumno pondrá en `config.yaml`.

## Paso 6 · Lo que no se debe poder hacer (solo mirar)

1. En la lista de Knowledge Bases, abre `taller-ejemplo` y mira su detalle. **No pulses nada que modifique**. Apunta si puedes verla.
2. Abre **IAM** y apunta si ves la lista de roles (es normal) y si la consola muestra avisos de permisos.

## Informe final

Escribe un informe con:

1. Una tabla con **cada paso** y su resultado: ✅ salió como se esperaba / ⚠️ salió, pero con algo confuso / ❌ no se pudo hacer.
2. Para cada ⚠️ y ❌: qué hiciste, el **mensaje de error exacto**, la captura y qué alternativa probaste.
3. **Huecos para la guía:** todo lo que un alumno que nunca ha usado AWS no sabría hacer sin ayuda (nombres de botones distintos de los del guion, pasos que no estaban, opciones por defecto peligrosas).
4. Tiempos: creación de la KB, sincronización y respuestas del Playground y del *Test*.
5. El ID de la KB creada.
