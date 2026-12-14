"""Políticas IAM del aula: mínimo privilegio para alumnos y rol de servicio de la KB."""
from aula.naming import DOCS_BUCKET, EXAMPLE_DOCS_PREFIX, EXAMPLE_VECTOR_BUCKET, KB_ROLE_PREFIX, OWNER_TAG_KEY, PERMANENT_TAG, REGION

EMBED_MODEL = "amazon.titan-embed-text-v2:0"


def _arns_vectores_ejemplo(account_id: str, region: str) -> list[str]:
    arn = f"arn:aws:s3vectors:{region}:{account_id}:bucket/{EXAMPLE_VECTOR_BUCKET}"
    return [arn, f"{arn}/*"]


def _deny_vectores_ejemplo(account_id: str, region: str) -> dict:
    """Deny sobre el vector bucket de la KB de ejemplo (para el alumno y para su rol de KB)."""
    return {
        "Sid": "ProtegerVectoresEjemplo",
        "Effect": "Deny",
        "Action": ["s3vectors:*"],
        "Resource": _arns_vectores_ejemplo(account_id, region),
    }


def student_policy(account_id: str, region: str = REGION) -> dict:
    bucket = f"arn:aws:s3:::{DOCS_BUCKET}"
    tag_key, tag_value = PERMANENT_TAG
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                # El taller usa S3 Vectors (decidido en el ensayo: la sincronización
                # de la KB gestionada era demasiado lenta). Cada alumno solo usa sus KB
                # (aislamiento por etiqueta propietario) y los recursos permanentes
                # se protegen con los Deny de más abajo.
                "Sid": "BedrockYVectores",
                "Effect": "Allow",
                "Action": ["bedrock:*", "s3vectors:*"],
                "Resource": "*",
            },
            {
                # La consola necesita listar buckets y su región
                "Sid": "ConsolaS3",
                "Effect": "Allow",
                "Action": ["s3:ListAllMyBuckets", "s3:GetBucketLocation"],
                "Resource": "*",
            },
            {
                # Avisos rojos de la consola que no bloquean pero confunden a los
                # alumnos (ensayo del 2026-12-14): asistente de KB y pestaña Observabilidad.
                # lambda:ListFunctions devuelve también las variables de entorno de las
                # funciones; se acepta porque la cuenta es exclusiva del taller y no tiene
                # Lambdas (comprobado 2026-12-14). No poner en esta cuenta Lambdas con
                # secretos en variables de entorno.
                "Sid": "LecturaConsola",
                "Effect": "Allow",
                "Action": ["lambda:ListFunctions", "cloudwatch:GetMetricData"],
                "Resource": "*",
            },
            {
                # Diálogo de borrado de la consola de S3 (aviso rojo, ensayo del 2026-12-14)
                "Sid": "VersionadoBucket",
                "Effect": "Allow",
                "Action": ["s3:GetBucketVersioning"],
                "Resource": bucket,
            },
            {
                # Raíz del bucket para navegar en la consola: solo con delimitador,
                # así no se pueden enumerar todas las claves de otros alumnos
                "Sid": "ListarRaiz",
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": bucket,
                "Condition": {
                    "StringEquals": {"s3:delimiter": ["/"]},
                    "StringEqualsIfExists": {"s3:prefix": [""]},
                },
            },
            {
                "Sid": "ListarSuCarpeta",
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": bucket,
                "Condition": {
                    "StringLike": {"s3:prefix": ["${aws:username}/", "${aws:username}/*"]}
                },
            },
            {
                "Sid": "LeerEscribirSuCarpeta",
                "Effect": "Allow",
                "Action": [
                    "s3:GetObject",
                    "s3:PutObject",
                    "s3:DeleteObject",
                    "s3:AbortMultipartUpload",
                    "s3:ListMultipartUploadParts",
                ],
                "Resource": f"{bucket}/${{aws:username}}/*",
            },
            {
                # Solo SU rol de KB (uno por alumno), y solo hacia Bedrock
                "Sid": "PasarRolKB",
                "Effect": "Allow",
                "Action": ["iam:PassRole"],
                "Resource": f"arn:aws:iam::{account_id}:role/{KB_ROLE_PREFIX}${{aws:username}}",
                "Condition": {
                    "StringEquals": {"iam:PassedToService": "bedrock.amazonaws.com"}
                },
            },
            {
                # Para que la consola muestre el rol existente
                "Sid": "VerRoles",
                "Effect": "Allow",
                "Action": ["iam:ListRoles", "iam:GetRole"],
                "Resource": "*",
            },
            {
                # La KB de ejemplo (etiquetada) no se puede romper ni reconfigurar
                "Sid": "ProtegerPermanentes",
                "Effect": "Deny",
                "Action": [
                    "bedrock:Delete*",
                    "bedrock:Update*",
                    "bedrock:CreateDataSource",
                    "bedrock:StartIngestionJob",
                    "bedrock:StopIngestionJob",
                    "bedrock:*KnowledgeBaseDocuments",
                    "bedrock:TagResource",
                ],
                "Resource": "*",
                "Condition": {"StringEquals": {f"aws:ResourceTag/{tag_key}": tag_value}},
            },
            {
                # Sin esto un alumno se quitaría la etiqueta de permanente o se la pondría a lo suyo
                "Sid": "EtiquetaTallerReservada",
                "Effect": "Deny",
                "Action": [
                    "bedrock:TagResource",
                    "bedrock:UntagResource",
                    "s3vectors:TagResource",
                    "s3vectors:UntagResource",
                    # Etiquetar al crear también cuenta: si no, un alumno se marcaría lo suyo
                    "bedrock:CreateKnowledgeBase",
                    "s3vectors:CreateVectorBucket",
                    "s3vectors:CreateIndex",
                ],
                "Resource": "*",
                "Condition": {"ForAnyValue:StringEqualsIgnoreCase": {"aws:TagKeys": [tag_key]}},
            },
            {
                # Toda KB nueva nace con la etiqueta propietario igual al usuario que la crea
                "Sid": "ExigirPropietario",
                "Effect": "Deny",
                "Action": ["bedrock:CreateKnowledgeBase"],
                "Resource": "*",
                "Condition": {"StringNotEqualsIgnoreCase": {f"aws:RequestTag/{OWNER_TAG_KEY}": "${aws:username}"}},
            },
            {
                # Solo se toca la KB propia; la KB de ejemplo (taller=permanente) queda exenta para poder consultarla
                "Sid": "SoloSuKB",
                "Effect": "Deny",
                "Action": [
                    "bedrock:Retrieve",
                    "bedrock:GetKnowledgeBase",
                    "bedrock:UpdateKnowledgeBase",
                    "bedrock:DeleteKnowledgeBase",
                    "bedrock:CreateDataSource",
                    "bedrock:GetDataSource",
                    "bedrock:UpdateDataSource",
                    "bedrock:DeleteDataSource",
                    "bedrock:ListDataSources",
                    "bedrock:StartIngestionJob",
                    "bedrock:StopIngestionJob",
                    "bedrock:GetIngestionJob",
                    "bedrock:ListIngestionJobs",
                    "bedrock:*KnowledgeBaseDocuments",
                ],
                "Resource": "*",
                "Condition": {
                    "StringNotEqualsIgnoreCase": {f"aws:ResourceTag/{OWNER_TAG_KEY}": "${aws:username}"},
                    "StringNotEquals": {f"aws:ResourceTag/{tag_key}": tag_value},
                },
            },
            {
                # Etiquetar solo lo propio. El Null deja pasar los recursos sin etiqueta: al crear la KB,
                # Bedrock autoriza también TagResource sobre un recurso aún sin etiquetas y sin el Null
                # la creación se denegaría (comprobado en el ensayo del 2026-12-14)
                "Sid": "EtiquetarSoloLoSuyo",
                "Effect": "Deny",
                "Action": ["bedrock:TagResource", "bedrock:UntagResource"],
                "Resource": "*",
                "Condition": {
                    "StringNotEqualsIgnoreCase": {f"aws:ResourceTag/{OWNER_TAG_KEY}": "${aws:username}"},
                    "Null": {f"aws:ResourceTag/{OWNER_TAG_KEY}": "false"},
                },
            },
            {
                # Sin esto un alumno se quitaría la etiqueta propietario de su KB
                "Sid": "PropietarioFijo",
                "Effect": "Deny",
                "Action": ["bedrock:UntagResource"],
                "Resource": "*",
                "Condition": {"ForAnyValue:StringEqualsIgnoreCase": {"aws:TagKeys": [OWNER_TAG_KEY]}},
            },
            {
                # Ningún alumno lee ni toca datos de vectores, ni los suyos: los maneja el rol de su KB; los buckets los borra `baja`.
                "Sid": "SinDatosDeVectores",
                "Effect": "Deny",
                "Action": [
                    "s3vectors:GetVectors",
                    "s3vectors:QueryVectors",
                    "s3vectors:ListVectors",
                    "s3vectors:PutVectors",
                    "s3vectors:DeleteVectors",
                    "s3vectors:DeleteIndex",
                    "s3vectors:DeleteVectorBucket",
                    "s3vectors:PutVectorBucketPolicy",
                    "s3vectors:DeleteVectorBucketPolicy",
                ],
                "Resource": "*",
            },
            # El almacén vectorial de la KB de ejemplo: ni escribir ni borrar
            _deny_vectores_ejemplo(account_id, region),
            {
                "Sid": "Prohibido",
                "Effect": "Deny",
                "Action": [
                    "aoss:*",
                    "iam:CreateRole",
                    "iam:AttachRolePolicy",
                    "iam:PutRolePolicy",
                    "bedrock:*Agent*",
                    "bedrock:*ModelCustomization*",
                    "bedrock:*CustomModel*",
                    "bedrock:*ProvisionedModelThroughput*",
                    # Solo las escrituras: List/Get los abre el panel "Probar" de la KB.
                    # ApplyGuardrail queda permitido (evaluación sin estado; el alumno
                    # no puede crear guardrails): aceptado.
                    "bedrock:CreateGuardrail",
                    "bedrock:CreateGuardrailVersion",
                    "bedrock:UpdateGuardrail",
                    "bedrock:DeleteGuardrail",
                    "bedrock:PutModelInvocationLoggingConfiguration",
                    "bedrock:DeleteModelInvocationLoggingConfiguration",
                ],
                "Resource": "*",
            },
            {
                # Bloqueo de región. NotAction deja pasar los servicios globales
                # que la consola usa (IAM, STS, lista de buckets, cuenta, avisos).
                "Sid": "SoloUnaRegion",
                "Effect": "Deny",
                "NotAction": [
                    "iam:*",
                    "sts:*",
                    "s3:ListAllMyBuckets",
                    "s3:GetBucketLocation",
                    "account:Get*",
                    "account:List*",
                    "support:*",
                    "health:Describe*",
                    "budgets:View*",
                    "cloudfront:List*",
                ],
                "Resource": "*",
                "Condition": {
                    "StringNotEquals": {"aws:RequestedRegion": region},
                    # Los perfiles de inferencia eu.* evalúan el modelo en cada región
                    # de destino; esta excepción deja pasar los de Nova.
                    "ArnNotLike": {
                        "bedrock:InferenceProfileArn": f"arn:aws:bedrock:{region}:{account_id}:inference-profile/eu.amazon.nova-*"
                    },
                },
            },
        ],
    }


def kb_role_trust(account_id: str) -> dict:
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "bedrock.amazonaws.com"},
                "Action": "sts:AssumeRole",
                "Condition": {
                    "StringEquals": {"aws:SourceAccount": account_id},
                    "ArnLike": {
                        "aws:SourceArn": f"arn:aws:bedrock:{REGION}:{account_id}:knowledge-base/*"
                    },
                },
            }
        ],
    }


def kb_role_policy(account_id: str, region: str, user: str) -> dict:
    """Rol de KB de un alumno: solo lee su carpeta (evita el confused deputy)."""
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": ["s3:GetObject"],
                "Resource": f"arn:aws:s3:::{DOCS_BUCKET}/{user}/*",
                "Condition": {"StringEquals": {"aws:ResourceAccount": account_id}},
            },
            {
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": f"arn:aws:s3:::{DOCS_BUCKET}",
                "Condition": {
                    "StringLike": {"s3:prefix": [f"{user}/", f"{user}/*"]},
                    "StringEquals": {"aws:ResourceAccount": account_id},
                },
            },
            {
                "Effect": "Allow",
                "Action": ["bedrock:InvokeModel"],
                "Resource": f"arn:aws:bedrock:{region}::foundation-model/{EMBED_MODEL}",
            },
            {
                "Effect": "Allow",
                "Action": ["s3vectors:*"],
                "Resource": f"arn:aws:s3vectors:{region}:{account_id}:bucket/*",
            },
            # El rol escribe con sus propios permisos: el Deny del alumno no le alcanza
            _deny_vectores_ejemplo(account_id, region),
        ],
    }


def example_kb_role_policy(account_id: str, region: str = REGION) -> dict:
    """Rol de la KB de ejemplo permanente: su carpeta de documentos y solo su vector bucket."""
    own = {"aws:ResourceAccount": account_id}
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": ["s3:GetObject"],
                "Resource": f"arn:aws:s3:::{DOCS_BUCKET}/{EXAMPLE_DOCS_PREFIX}*",
                "Condition": {"StringEquals": own},
            },
            {
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": f"arn:aws:s3:::{DOCS_BUCKET}",
                "Condition": {
                    "StringLike": {"s3:prefix": [EXAMPLE_DOCS_PREFIX, EXAMPLE_DOCS_PREFIX + "*"]},
                    "StringEquals": own,
                },
            },
            {
                "Effect": "Allow",
                "Action": ["bedrock:InvokeModel"],
                "Resource": f"arn:aws:bedrock:{region}::foundation-model/{EMBED_MODEL}",
            },
            {
                "Effect": "Allow",
                "Action": ["s3vectors:*"],
                "Resource": _arns_vectores_ejemplo(account_id, region),
            },
        ],
    }
