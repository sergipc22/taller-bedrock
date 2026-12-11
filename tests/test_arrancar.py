"""Pruebas del script `arrancar` en un directorio temporal, con `uv` y `npm` falsos."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture
def proyecto(tmp_path):
    shutil.copy(RAIZ / "arrancar", tmp_path / "arrancar")
    shutil.copy(RAIZ / ".env.example", tmp_path / ".env.example")
    (tmp_path / "app" / "frontend" / "dist").mkdir(parents=True)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    stub = bin_ / "uv"
    stub.write_text(
        '#!/bin/bash\n'
        'echo "UV_ARGS: $*"\n'
        'echo "KEY=[$AWS_ACCESS_KEY_ID] SECRET=[$AWS_SECRET_ACCESS_KEY] REGION=[$AWS_REGION]"\n'
    )
    stub.chmod(0o755)
    npm = bin_ / "npm"
    npm.write_text('#!/bin/bash\necho "NPM_ARGS: $*"\n')
    npm.chmod(0o755)
    return tmp_path


def ejecutar(p):
    env = {**os.environ, "PATH": f"{p / 'bin'}:{os.environ['PATH']}"}
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_REGION"):
        env.pop(k, None)
    return subprocess.run(
        ["bash", str(p / "arrancar")], cwd=p, env=env, capture_output=True, text=True
    )


def test_no_env_creates_it_and_exits_1_with_message(proyecto):
    r = ejecutar(proyecto)
    assert r.returncode == 1
    assert (proyecto / ".env").exists()
    assert ".env" in r.stdout + r.stderr
    assert "UV_ARGS" not in r.stdout


def test_placeholder_key_exits_1_naming_AWS_ACCESS_KEY_ID(proyecto):
    shutil.copy(proyecto / ".env.example", proyecto / ".env")
    r = ejecutar(proyecto)
    assert r.returncode == 1
    assert "AWS_ACCESS_KEY_ID" in r.stdout + r.stderr
    assert "UV_ARGS" not in r.stdout


def test_empty_secret_exits_1_naming_it(proyecto):
    (proyecto / ".env").write_text(
        "AWS_ACCESS_KEY_ID=AKIAREAL\nAWS_SECRET_ACCESS_KEY=\nAWS_REGION=eu-central-1\n"
    )
    r = ejecutar(proyecto)
    assert r.returncode == 1
    assert "AWS_SECRET_ACCESS_KEY" in r.stdout + r.stderr


def test_whitespace_trimmed(proyecto):
    (proyecto / ".env").write_text(
        "AWS_ACCESS_KEY_ID=  AKIAREAL  \nAWS_SECRET_ACCESS_KEY=\tsecreto123 \r\nAWS_REGION= eu-central-1\n"
    )
    r = ejecutar(proyecto)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "KEY=[AKIAREAL] SECRET=[secreto123] REGION=[eu-central-1]" in r.stdout
    assert "run uvicorn taller.main:app --app-dir app/backend --host 0.0.0.0 --port 8080" in r.stdout


def test_builds_frontend_when_dist_missing(proyecto):
    shutil.rmtree(proyecto / "app" / "frontend" / "dist")
    (proyecto / ".env").write_text(
        "AWS_ACCESS_KEY_ID=AKIAREAL\nAWS_SECRET_ACCESS_KEY=secreto123\nAWS_REGION=eu-central-1\n"
    )
    r = ejecutar(proyecto)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "NPM_ARGS: ci --prefix app/frontend" in r.stdout
    assert "NPM_ARGS: run build --prefix app/frontend" in r.stdout


def test_never_prints_secret_values_on_errors(proyecto):
    (proyecto / ".env").write_text(
        "AWS_ACCESS_KEY_ID=AKIAREAL\nAWS_SECRET_ACCESS_KEY=PEGA_AQUI_TU_CLAVE_SECRETA\nAWS_REGION=eu-central-1\n"
    )
    r = ejecutar(proyecto)
    assert r.returncode == 1
    assert "AKIAREAL" not in r.stdout + r.stderr
