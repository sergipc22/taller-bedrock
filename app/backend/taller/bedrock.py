"""Preguntas a Bedrock: el corazón del taller.

Cada pregunta hace DOS llamadas a Bedrock:
  1. retrieve_and_generate: busca fragmentos en la Knowledge Base y genera la respuesta con citas.
  2. retrieve: repite solo la búsqueda para obtener la puntuación (score) de cada fragmento,
     porque retrieve_and_generate no la devuelve. Sirve para el panel didáctico.
"""
import time
from dataclasses import dataclass

from botocore.exceptions import ClientError

from taller.citations import describe_location, parse_citations
from taller.config import Config
from taller.errors import translate_aws_error
from taller.models import model_arn
from taller.prompt import NO_INFO_TEXT, build_prompt_template, is_bedrock_no_info, remove_inner_marker, strip_no_info_marker


@dataclass
class Answer:
    answer: str
    grounded: bool  # ¿la respuesta se apoya en documentos?
    citations: list[dict]
    session_id: str | None
    config_hash: str
    session_reset: bool  # True si hemos empezado una conversación nueva
    bedrock: dict  # lo que se enseña en el panel: petición, fragmentos y latencia


def _is_session_error(exc: ClientError) -> bool:
    error = exc.response.get("Error", {})
    return error.get("Code") == "ValidationException" and "session" in error.get("Message", "").lower()


def ask(
    question: str,
    config: Config,
    session_id: str | None,
    config_hash: str | None,
    *,
    agent_runtime,
    account_id: str,
    region: str,
) -> Answer:
    b = config.bedrock

    # Si el alumno ha cambiado config.yaml, la conversación anterior ya no vale
    session_reset = config_hash is not None and config_hash != config.fingerprint
    if session_reset:
        session_id = None

    # Un chunk (fragmento) es un trozo de documento; numberOfResults = cuántos recupera
    search = {"vectorSearchConfiguration": {"numberOfResults": b.chunks}}
    request: dict = {
        "input": {"text": question},
        "retrieveAndGenerateConfiguration": {
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": b.knowledge_base_id,
                "modelArn": model_arn(b.model_id, region, account_id),
                "retrievalConfiguration": search,
                "generationConfiguration": {
                    # Las instrucciones del alumno (config.yaml) dentro de la plantilla de Bedrock
                    "promptTemplate": {"textPromptTemplate": build_prompt_template(config.instructions)},
                    # temperature: 0 = respuestas más fijas, 1 = más creativas; maxTokens: longitud máxima
                    "inferenceConfig": {
                        "textInferenceConfig": {"temperature": b.temperature, "maxTokens": b.max_tokens}
                    },
                },
            },
        },
    }
    if session_id:
        request["sessionId"] = session_id  # con sessionId, Bedrock recuerda la conversación

    started = time.perf_counter()
    try:
        try:
            response = agent_runtime.retrieve_and_generate(**request)
        except ClientError as exc:
            if "sessionId" not in request or not _is_session_error(exc):
                raise
            # La sesión caducó (Bedrock las borra al rato): reintentamos una vez sin ella
            del request["sessionId"]
            session_reset = True
            response = agent_runtime.retrieve_and_generate(**request)
    except Exception as exc:
        raise translate_aws_error(exc) from exc

    # Segunda llamada, solo para el panel: si falla, la respuesta sigue valiendo
    retrieved: list[dict] = []
    try:
        found = agent_runtime.retrieve(
            knowledgeBaseId=b.knowledge_base_id,
            retrievalQuery={"text": question},
            retrievalConfiguration=search,
        )
        for r in found.get("retrievalResults", []):
            described = describe_location(r.get("location"))
            source = described[1] if described else ""
            retrieved.append({"text": r["content"]["text"], "source": source, "score": r.get("score")})
    except Exception:
        retrieved = []
    latency_ms = int((time.perf_counter() - started) * 1000)

    text, no_info = strip_no_info_marker(response["output"]["text"])
    citations = [] if no_info else parse_citations(response)
    for citation in citations:
        citation["supports"] = [remove_inner_marker(s) for s in citation["supports"]]
    grounded = bool(citations)  # sin citas, la respuesta no se apoya en documentos
    if not grounded and is_bedrock_no_info(text):
        text = NO_INFO_TEXT  # Bedrock la devuelve en inglés

    return Answer(
        answer=text,
        grounded=grounded,
        citations=citations,
        session_id=response.get("sessionId"),
        config_hash=config.fingerprint,
        session_reset=session_reset,
        bedrock={"request": request, "retrieved": retrieved, "latencyMs": latency_ms},
    )
