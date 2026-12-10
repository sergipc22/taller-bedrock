"""Guarda global: ningún test puede llamar a AWS de verdad."""
import pytest


@pytest.fixture(autouse=True)
def block_aws(monkeypatch):
    # Credenciales falsas: así boto3 nunca usa las reales del entorno
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-central-1")

    def forbidden(*args, **kwargs):
        raise RuntimeError("Un test ha intentado llamar a AWS")

    # Toda petición HTTP de boto3 pasa por aquí
    monkeypatch.setattr("botocore.httpsession.URLLib3Session.send", forbidden)
