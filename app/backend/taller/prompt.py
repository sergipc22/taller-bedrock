NO_INFO_MARKER = "SIN_RESPALDO:"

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


def strip_no_info_marker(answer: str) -> tuple[str, bool]:
    """Devuelve (texto, sin_respaldo). El marcador solo cuenta al principio."""
    stripped = answer.strip()
    if stripped.startswith(NO_INFO_MARKER):
        return stripped[len(NO_INFO_MARKER) :].strip(), True
    return answer, False
