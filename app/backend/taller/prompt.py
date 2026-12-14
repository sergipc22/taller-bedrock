import re

NO_INFO_MARKER = "SIN_RESPALDO:"
NO_INFO_TEXT = "Ninguno de los fragmentos recuperados responde a la pregunta."
# Frase fija (en inglés) con la que Bedrock responde cuando no encuentra nada
_BEDROCK_NO_INFO = "the model cannot find sufficient information to answer the question"

RESERVED = ("$search_results$", "$output_format_instructions$")


def build_prompt_template(instructions: str) -> str:
    """Plantilla del prompt: instrucciones del alumno + regla del marcador +
    marcadores de Bedrock, cada uno exactamente una vez."""
    for marker in RESERVED:
        instructions = instructions.replace(marker, "")
    return (
        f"{instructions.strip()}\n\n"
        "Si los fragmentos no contienen la respuesta, responde únicamente con el "
        f"texto '{NO_INFO_MARKER}' seguido de una breve explicación. No inventes nada.\n\n"
        # Sin este marcador, Bedrock puede devolver la respuesta sin citas.
        "$output_format_instructions$\n\n"
        "Fragmentos recuperados:\n$search_results$"
    )


def remove_inner_marker(text: str) -> str:
    """Quita cada marcador y los espacios o tabuladores que lo siguen."""
    return re.sub(re.escape(NO_INFO_MARKER) + r"[ \t]*", "", text)


def is_bedrock_no_info(text: str) -> bool:
    """¿Es la frase en inglés con la que Bedrock dice que no encuentra nada?"""
    return text.strip().rstrip(".").strip().lower() == _BEDROCK_NO_INFO


def strip_no_info_marker(answer: str) -> tuple[str, bool]:
    """Devuelve (texto, sin_respaldo). Al principio el marcador significa "sin
    respaldo"; en medio del texto es ruido y se quita."""
    stripped = answer.strip()
    if stripped.startswith(NO_INFO_MARKER):
        return stripped[len(NO_INFO_MARKER) :].strip(), True
    return remove_inner_marker(answer), False
