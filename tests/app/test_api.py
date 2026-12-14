from pathlib import Path

import pytest
from botocore.exceptions import NoCredentialsError
from fastapi.testclient import TestClient

from taller import main
from taller.bedrock import Answer
from taller.errors import AppError

EXAMPLE = (Path(__file__).resolve().parents[2] / "config.yaml").read_text(encoding="utf-8").replace("PONAQUITUID", "ABCDEFGHIJ")


@pytest.fixture
def config_file(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(EXAMPLE, encoding="utf-8")
    return path


def make_client(config_file, account_id_factory=lambda: "123456789012"):
    app = main.create_app(
        config_path=config_file,
        agent_runtime_factory=lambda: object(),
        account_id_factory=account_id_factory,
    )
    return TestClient(app)


def fake_answer(**kwargs):
    return Answer(
        answer="Hola", grounded=True, citations=[], session_id="s-1",
        config_hash="abc", session_reset=False, bedrock={"latencyMs": 1},
    )


def test_assistant_returns_public_config(config_file):
    body = make_client(config_file).get("/api/assistant").json()
    assert set(body) == {"name", "color", "emoji", "welcome", "examples", "configHash"}
    assert body["name"] == "Mi asistente"


def test_assistant_invalid_config_returns_422_with_line(config_file):
    config_file.write_text("asistente: [\n", encoding="utf-8")
    response = make_client(config_file).get("/api/assistant")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["kind"] == "config"
    assert set(error) == {"kind", "message", "field", "line"}
    assert error["line"] is not None


def test_config_fixed_without_restart(config_file):
    config_file.write_text("asistente: [\n", encoding="utf-8")
    client = make_client(config_file)
    assert client.get("/api/assistant").status_code == 422
    config_file.write_text(EXAMPLE, encoding="utf-8")
    assert client.get("/api/assistant").status_code == 200


def test_ask_happy_path_shape(config_file, monkeypatch):
    monkeypatch.setattr(main, "ask", lambda *a, **k: fake_answer())
    response = make_client(config_file).post("/api/ask", json={"question": "¿Hola?"})
    assert response.status_code == 200
    assert set(response.json()) == {
        "answer", "grounded", "citations", "sessionId", "configHash", "sessionReset", "bedrock",
    }


def test_ask_empty_question_400(config_file):
    response = make_client(config_file).post("/api/ask", json={"question": ""})
    assert response.status_code == 400
    assert response.json()["error"]["kind"] == "unknown"


def test_ask_maps_app_error_status(config_file, monkeypatch):
    def boom(*a, **k):
        raise AppError(kind="throttled", message="Espera unos segundos.", status=429)

    monkeypatch.setattr(main, "ask", boom)
    response = make_client(config_file).post("/api/ask", json={"question": "¿Hola?"})
    assert response.status_code == 429
    assert response.json()["error"]["kind"] == "throttled"


def test_missing_credentials_message(config_file):
    def no_credentials():
        raise NoCredentialsError()

    client = make_client(config_file, account_id_factory=no_credentials)
    response = client.post("/api/ask", json={"question": "¿Hola?"})
    assert response.status_code == 401
    assert response.json()["error"]["kind"] == "credentials"


def test_root_without_dist_explains(config_file, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DIST", tmp_path / "no-dist")
    response = make_client(config_file).get("/")
    assert "Falta compilar el frontend: ejecuta ./arrancar" in response.text


def test_non_utf8_config_returns_422(config_file):
    # 0xF3 es «ó» en latin-1 y no es UTF-8 válido
    config_file.write_bytes(EXAMPLE.encode("utf-8") + b"# \xf3\n")
    response = make_client(config_file).get("/api/assistant")
    assert response.status_code == 422
    assert response.json()["error"]["kind"] == "config"
