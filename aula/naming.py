"""Nombres fijos del aula (cuenta dedicada del taller)."""

ACCOUNT_ID = "452654868747"
REGION = "eu-central-1"
DOCS_BUCKET = "taller-bedrock-docs-452654868747"
KB_ROLE = "taller-bedrock-kb"
PERMANENT_TAG = ("taller", "permanente")


def user_name(session: str, n: int) -> str:
    return f"taller-{session}-alumno{n:02d}"


def group_name(session: str) -> str:
    return f"taller-{session}"
