"""Nombres fijos del aula (cuenta dedicada del taller)."""

ACCOUNT_ID = "452654868747"
REGION = "eu-central-1"
DOCS_BUCKET = "taller-bedrock-docs-452654868747"
KB_ROLE_PREFIX = "taller-bedrock-kb-"
SESSION_TAG_KEY = "taller-sesion"
PERMANENT_TAG = ("taller", "permanente")


def user_name(session: str, n: int) -> str:
    return f"taller-{session}-alumno{n:02d}"


def group_name(session: str) -> str:
    return f"taller-{session}"


def kb_role_name(user: str) -> str:
    """Rol de servicio de la KB de un alumno (uno por alumno, límite IAM de 64)."""
    name = f"{KB_ROLE_PREFIX}{user}"
    if len(name) > 64:
        raise ValueError(f"Nombre de rol demasiado largo ({len(name)} > 64): {name}")
    return name
