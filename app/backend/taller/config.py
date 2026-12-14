"""Lee y valida config.yaml. Los errores salen en castellano, para que el alumno los entienda."""
import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

# Por defecto, config.yaml en la raíz del repo; se puede cambiar con TALLER_CONFIG
CONFIG_PATH = Path(
    os.environ.get("TALLER_CONFIG") or Path(__file__).resolve().parents[3] / "config.yaml"
)

PLACEHOLDER_KB_ID = "PONAQUITUID"


@dataclass(frozen=True)
class AssistantConfig:
    name: str
    color: str
    emoji: str
    welcome: str
    examples: list[str]


@dataclass(frozen=True)
class BedrockConfig:
    knowledge_base_id: str
    model_id: str
    temperature: float
    max_tokens: int
    chunks: int


@dataclass(frozen=True)
class Config:
    assistant: AssistantConfig
    bedrock: BedrockConfig
    instructions: str
    fingerprint: str


class ConfigError(Exception):
    def __init__(self, message: str, field: str | None = None, line: int | None = None):
        super().__init__(message)
        self.message = message
        self.field = field
        self.line = line


def _section(data: dict, key: str) -> dict:
    value = data.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"Falta la sección «{key}» en config.yaml.", field=key)
    return value


def _text(section: dict, section_name: str, key: str, required: bool = True) -> str:
    field = f"{section_name}.{key}"
    value = section.get(key)
    if not required:
        # Opcional: ausente o vacío vale; solo rechazamos algo que no sea texto
        if value is None or (isinstance(value, str) and not value.strip()):
            return ""
        if not isinstance(value, str):
            raise ConfigError(f"«{field}» tiene que ser un texto.", field=field)
        return value.strip()
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"«{field}» no puede estar vacío.", field=field)
    return value.strip()


def _number(section: dict, section_name: str, key: str, low: float, high: float, integer: bool) -> float:
    field = f"{section_name}.{key}"
    value = section.get(key)
    kind = int if integer else (int, float)
    # bool es subclase de int en Python: lo descartamos a mano
    if isinstance(value, bool) or not isinstance(value, kind) or not low <= value <= high:
        tipo = "un número entero" if integer else "un número"
        raise ConfigError(f"«{field}» tiene que ser {tipo} entre {low:g} y {high:g}.", field=field)
    return value


def load_config(path: Path) -> Config:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"No encuentro el fichero config.yaml ({path}).") from None
    except UnicodeDecodeError:
        raise ConfigError(
            "config.yaml no está guardado en UTF-8: vuelve a guardarlo con codificación UTF-8."
        ) from None
    except OSError as e:
        raise ConfigError(f"No puedo leer config.yaml ({path}): {e.strerror or type(e).__name__}.") from None
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        line = mark.line + 1 if mark else None
        donde = f" (línea {line})" if line else ""
        raise ConfigError(f"config.yaml no es un YAML válido{donde}: revisa sangrías y tabuladores.", line=line) from None

    if not isinstance(data, dict):
        raise ConfigError("config.yaml está vacío o no tiene el formato esperado.")

    # --- asistente ---
    a = _section(data, "asistente")
    color = _text(a, "asistente", "color")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ConfigError("«asistente.color» tiene que ser un color como #1e3a8a.", field="asistente.color")
    examples = a.get("preguntas_ejemplo") or []
    if not isinstance(examples, list) or len(examples) > 6 or not all(isinstance(x, str) for x in examples):
        raise ConfigError(
            "«asistente.preguntas_ejemplo» tiene que ser una lista de hasta 6 textos.",
            field="asistente.preguntas_ejemplo",
        )
    assistant = AssistantConfig(
        name=_text(a, "asistente", "nombre"),
        color=color,
        emoji=_text(a, "asistente", "emoji", required=False),
        welcome=_text(a, "asistente", "bienvenida"),
        examples=examples,
    )

    # --- bedrock ---
    b = _section(data, "bedrock")
    kb_id = _text(b, "bedrock", "knowledge_base_id")
    if kb_id == PLACEHOLDER_KB_ID:
        raise ConfigError(
            "Todavía no has puesto el ID de tu Knowledge Base (bedrock.knowledge_base_id).",
            field="bedrock.knowledge_base_id",
        )
    if not re.fullmatch(r"[0-9A-Z]{10}", kb_id):
        raise ConfigError(
            "«bedrock.knowledge_base_id» tiene que tener 10 caracteres, en mayúsculas y cifras.",
            field="bedrock.knowledge_base_id",
        )
    bedrock = BedrockConfig(
        knowledge_base_id=kb_id,
        model_id=_text(b, "bedrock", "modelo"),
        temperature=float(_number(b, "bedrock", "temperatura", 0, 1, integer=False)),
        max_tokens=int(_number(b, "bedrock", "max_tokens", 1, 4096, integer=True)),
        chunks=int(_number(b, "bedrock", "fragmentos", 1, 20, integer=True)),
    )

    prompt = data.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ConfigError("«prompt» no puede estar vacío.", field="prompt")

    # La huella solo cubre lo que cambia las respuestas: cambiar el color no reinicia la conversación
    raw = json.dumps({"bedrock": b, "prompt": prompt}, sort_keys=True, ensure_ascii=False)
    fingerprint = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

    return Config(assistant, bedrock, prompt, fingerprint)
