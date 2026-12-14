from taller.prompt import NO_INFO_MARKER, build_prompt_template, is_bedrock_no_info, strip_no_info_marker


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
    assert strip_no_info_marker("Respuesta con SIN_RESPALDO: dentro") == ("Respuesta con dentro", False)


def test_inner_marker_is_removed_keeping_explanation():
    assert strip_no_info_marker("Son 15 días. SIN_RESPALDO: No consta lo del ordenador.") == (
        "Son 15 días. No consta lo del ordenador.",
        False,
    )
    assert strip_no_info_marker("Son 15 días.\n\nSIN_RESPALDO: No consta.") == ("Son 15 días.\n\nNo consta.", False)


def test_bedrock_no_info_sentence_is_recognised():
    assert is_bedrock_no_info("The model cannot find sufficient information to answer the question.")
    assert is_bedrock_no_info("  the model cannot find sufficient information to answer the question \n")
    assert not is_bedrock_no_info("Son 15 días.")


def test_marker_wrapped_in_quotes_or_bold_is_still_the_marker():
    assert strip_no_info_marker("'SIN_RESPALDO:' No consta.") == ("No consta.", True)
    assert strip_no_info_marker('"SIN_RESPALDO:" No consta.') == ("No consta.", True)
    assert strip_no_info_marker("**SIN_RESPALDO:** No consta.") == ("No consta.", True)
    assert strip_no_info_marker("**SIN_RESPALDO**: No consta.") == ("No consta.", True)


def test_inner_marker_with_quotes_or_bold_is_removed_cleanly():
    assert strip_no_info_marker("Son 15 días. 'SIN_RESPALDO:' No consta lo del ordenador.") == (
        "Son 15 días. No consta lo del ordenador.",
        False,
    )
    assert strip_no_info_marker("Son 15 días. **SIN_RESPALDO:** No consta.") == ("Son 15 días. No consta.", False)
