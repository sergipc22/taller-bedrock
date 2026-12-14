"""Nombres fijos del aula (cuenta dedicada del taller)."""
import re

ACCOUNT_ID = "452654868747"
REGION = "eu-central-1"
DOCS_BUCKET = "taller-bedrock-docs-452654868747"
KB_ROLE_PREFIX = "taller-bedrock-kb-"
SESSION_TAG_KEY = "taller-sesion"
PERMANENT_TAG = ("taller", "permanente")
# Etiqueta con el usuario IAM del alumno que es dueño de una KB (aislamiento entre alumnos)
OWNER_TAG_KEY = "propietario"
# Rol de servicio de la KB de ejemplo permanente; no empieza por KB_ROLE_PREFIX, así que baja no lo borra
EXAMPLE_KB_ROLE = "taller-bedrock-ejemplo-kb"
# Carpeta de los documentos de la KB de ejemplo en DOCS_BUCKET
EXAMPLE_DOCS_PREFIX = "ejemplo/"
# Vector bucket de la KB de ejemplo permanente; lo crea aula.ejemplo
EXAMPLE_VECTOR_BUCKET = "taller-ejemplo-vectores"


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


# Máx. 30: "taller-bedrock-kb-" (18) + "taller-" (7) + sesión + "-alumnoNN" (9) <= 64
SESSION_MAX = 30
_SESSION_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,%d}" % (SESSION_MAX - 1))
SESSION_MSG = f"La sesión solo admite minúsculas, dígitos y guiones (máx. {SESSION_MAX})."


def valid_session(session: str) -> bool:
    return bool(_SESSION_RE.fullmatch(session))
