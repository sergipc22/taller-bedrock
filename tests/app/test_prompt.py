from taller.prompt import NO_INFO_MARKER, build_prompt_template, strip_no_info_marker


def test_template_contains_each_marker_once():
    template = build_prompt_template("Eres un asistente.\n$search_results$\n$output_format_instructions$")

    assert template.count("$search_results$") == 1
    assert template.count("$output_format_instructions$") == 1
    assert template.index("Eres un asistente.") < template.index("$output_format_instructions$")
    assert template.index("$output_format_instructions$") < template.index("$search_results$")


def test_template_mentions_no_info_marker():
    assert NO_INFO_MARKER in build_prompt_template("Hola")


def test_strip_marker_only_at_start():
    assert strip_no_info_marker("  SIN_RESPALDO: No lo sé.") == ("No lo sé.", True)
    assert strip_no_info_marker("Respuesta con SIN_RESPALDO: dentro") == (
        "Respuesta con SIN_RESPALDO: dentro",
        False,
    )
