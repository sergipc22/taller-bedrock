from pathlib import Path

import pytest

from taller.config import ConfigError, load_config

REPO_CONFIG = Path(__file__).resolve().parents[2] / "config.yaml"

BASE = """\
asistente:
  nombre: "Test"
  color: "#1e3a8a"
  bienvenida: "Hola"
bedrock:
  knowledge_base_id: "ABCDEFGHIJ"
  modelo: "eu.amazon.nova-lite-v1:0"
  temperatura: 0.2
  max_tokens: 800
  fragmentos: 5
prompt: |
  Responde breve.
"""


def write(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def error_for(tmp_path, text) -> ConfigError:
    with pytest.raises(ConfigError) as info:
        load_config(write(tmp_path, text))
    return info.value


def test_loads_example_config(tmp_path):
    text = REPO_CONFIG.read_text(encoding="utf-8").replace("PONAQUITUID", "ABCDEFGHIJ")
    cfg = load_config(write(tmp_path, text))
    assert cfg.bedrock.chunks == 5
    assert cfg.bedrock.model_id == "eu.amazon.nova-lite-v1:0"


def test_yaml_syntax_error_reports_line(tmp_path):
    e = error_for(tmp_path, "asistente:\n  nombre: x\n\tcolor: y\n")
    assert e.line == 3


def test_invalid_temperature_names_field(tmp_path):
    e = error_for(tmp_path, BASE.replace("temperatura: 0.2", "temperatura: alta"))
    assert e.field == "bedrock.temperatura"


def test_invalid_color(tmp_path):
    e = error_for(tmp_path, BASE.replace("#1e3a8a", "rojo"))
    assert e.field == "asistente.color"


def test_missing_section(tmp_path):
    text = BASE.split("bedrock:")[0] + "prompt: hola\n"
    e = error_for(tmp_path, text)
    assert e.field == "bedrock"


def test_placeholder_kb_id_has_friendly_message(tmp_path):
    e = error_for(tmp_path, BASE.replace("ABCDEFGHIJ", "PONAQUITUID"))
    assert "Todavía no has puesto el ID" in e.message


def test_fingerprint_ignores_assistant_section(tmp_path):
    base = load_config(write(tmp_path, BASE))
    color = load_config(write(tmp_path, BASE.replace("#1e3a8a", "#000000")))
    chunks = load_config(write(tmp_path, BASE.replace("fragmentos: 5", "fragmentos: 6")))
    assert color.fingerprint == base.fingerprint
    assert chunks.fingerprint != base.fingerprint


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError) as info:
        load_config(tmp_path / "config.yaml")
    assert "config.yaml" in info.value.message


def test_empty_emoji_is_allowed(tmp_path):
    text = BASE.replace('  color: "#1e3a8a"\n', '  color: "#1e3a8a"\n  emoji: ""\n')
    assert load_config(write(tmp_path, text)).assistant.emoji == ""


def test_non_utf8_file_is_config_error(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_bytes(BASE.replace("Hola", "Hola, ¿qué tal? ó").encode("latin-1"))
    with pytest.raises(ConfigError) as info:
        load_config(path)
    assert "UTF-8" in info.value.message


def test_unreadable_path_is_config_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path)  # un directorio
