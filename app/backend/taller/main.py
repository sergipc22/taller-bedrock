"""API HTTP del taller y servidor del frontend compilado."""
import os
from pathlib import Path
from typing import Any, Callable

import boto3
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from taller.bedrock import ask
from taller.config import CONFIG_PATH, ConfigError, load_config
from taller.errors import AppError, translate_aws_error

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    sessionId: str | None = None
    configHash: str | None = None


def error_response(kind: str, message: str, status: int, detail: str | None = None) -> JSONResponse:
    return JSONResponse(
        {"error": {"kind": kind, "message": message, "detail": detail}}, status_code=status
    )


def config_error_response(exc: ConfigError) -> JSONResponse:
    body = {"kind": "config", "message": exc.message, "field": exc.field, "line": exc.line}
    return JSONResponse({"error": body}, status_code=422)


def create_app(
    *,
    config_path: Path,
    agent_runtime_factory: Callable[[], Any],
    account_id_factory: Callable[[], str],
) -> FastAPI:
    app = FastAPI()
    region = os.environ.get("AWS_REGION", "eu-central-1")
    cache: dict[str, Any] = {}  # clientes y account_id: se crean una sola vez, al primer uso

    def agent_runtime() -> Any:
        if "runtime" not in cache:
            cache["runtime"] = agent_runtime_factory()
        return cache["runtime"]

    def account_id() -> str:
        if "account" not in cache:
            try:
                cache["account"] = account_id_factory()
            except Exception as exc:
                raise translate_aws_error(exc) from exc
        return cache["account"]

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        return error_response("unknown", "La pregunta debe tener entre 1 y 1000 caracteres.", 400)

    @app.get("/api/assistant")
    def assistant():
        # La configuración se lee en cada petición: el alumno edita config.yaml sin reiniciar
        try:
            config = load_config(config_path)
        except ConfigError as exc:
            return config_error_response(exc)
        a = config.assistant
        return {
            "name": a.name, "color": a.color, "emoji": a.emoji,
            "welcome": a.welcome, "examples": a.examples, "configHash": config.fingerprint,
        }

    @app.post("/api/ask")
    def ask_question(body: AskRequest):
        try:
            config = load_config(config_path)
            answer = ask(
                body.question, config, body.sessionId, body.configHash,
                agent_runtime=agent_runtime(), account_id=account_id(), region=region,
            )
        except ConfigError as exc:
            return config_error_response(exc)
        except AppError as exc:
            return error_response(exc.kind, exc.message, exc.status, exc.detail)
        return {
            "answer": answer.answer, "grounded": answer.grounded, "citations": answer.citations,
            "sessionId": answer.session_id, "configHash": answer.config_hash,
            "sessionReset": answer.session_reset, "bedrock": answer.bedrock,
        }

    # Frontend compilado, después de las rutas de la API
    if DIST.is_dir():
        app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
    else:
        @app.get("/")
        def missing_frontend():
            return PlainTextResponse("Falta compilar el frontend: ejecuta ./arrancar")

    return app


def _agent_runtime():
    return boto3.client(
        "bedrock-agent-runtime", region_name=os.environ.get("AWS_REGION", "eu-central-1")
    )


def _account_id() -> str:
    sts = boto3.client("sts", region_name=os.environ.get("AWS_REGION", "eu-central-1"))
    return sts.get_caller_identity()["Account"]


app = create_app(
    config_path=CONFIG_PATH, agent_runtime_factory=_agent_runtime, account_id_factory=_account_id
)
