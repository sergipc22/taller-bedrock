"""Políticas IAM del aula: mínimo privilegio para alumnos y rol de servicio de la KB."""
from aula.naming import DOCS_BUCKET, KB_ROLE, REGION

EMBED_MODEL = "amazon.titan-embed-text-v2:0"


def student_policy(account_id: str, region: str = REGION) -> dict:
    bucket = f"arn:aws:s3:::{DOCS_BUCKET}"
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                # Managed KB (bedrock:*) y S3 Vectors se deciden en el ensayo real:
                # se permiten ambas; lo peligroso va en el Deny de abajo.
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
                # "" permite listar la raíz para navegar; luego solo su carpeta
                "Sid": "ListarSuCarpeta",
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": bucket,
                "Condition": {
                    "StringLike": {
                        "s3:prefix": ["", "${aws:username}/", "${aws:username}/*"]
                    }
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
                # Solo el rol de la KB, y solo hacia Bedrock
                "Sid": "PasarRolKB",
                "Effect": "Allow",
                "Action": ["iam:PassRole"],
                "Resource": f"arn:aws:iam::{account_id}:role/{KB_ROLE}",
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
                    "bedrock:*Guardrail*",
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
                "Condition": {"StringNotEquals": {"aws:RequestedRegion": region}},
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


def kb_role_policy(account_id: str, region: str = REGION) -> dict:
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": ["s3:GetObject", "s3:ListBucket"],
                "Resource": [
                    f"arn:aws:s3:::{DOCS_BUCKET}",
                    f"arn:aws:s3:::{DOCS_BUCKET}/*",
                ],
                "Condition": {"StringEquals": {"aws:ResourceAccount": account_id}},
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
        ],
    }
