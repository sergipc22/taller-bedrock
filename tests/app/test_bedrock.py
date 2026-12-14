import boto3
import pytest
from botocore.stub import Stubber

from taller.bedrock import ask
from taller.config import AssistantConfig, BedrockConfig, Config
from taller.errors import AppError
from taller.prompt import NO_INFO_MARKER, NO_INFO_TEXT, build_prompt_template

ACCOUNT = "452654868747"
REGION = "eu-central-1"
URI = "s3://bucket/reglamento.pdf"

CONFIG = Config(
    assistant=AssistantConfig("Test", "#1e3a8a", "", "Hola", []),
    bedrock=BedrockConfig("ABCDEFGHIJ", "eu.amazon.nova-lite-v1:0", 0.3, 512, 4),
    instructions="Responde con los fragmentos.",
    fingerprint="abc123",
)


@pytest.fixture
def runtime():
    client = boto3.client("bedrock-agent-runtime", region_name=REGION)
    with Stubber(client) as stubber:
        client.stubber = stubber  # atajo para los tests
        yield client


def generate_params(question, session_id=None):
    kb = {
        "knowledgeBaseId": "ABCDEFGHIJ",
        "modelArn": f"arn:aws:bedrock:{REGION}:{ACCOUNT}:inference-profile/eu.amazon.nova-lite-v1:0",
        "retrievalConfiguration": {"vectorSearchConfiguration": {"numberOfResults": 4}},
        "generationConfiguration": {
            "promptTemplate": {"textPromptTemplate": build_prompt_template(CONFIG.instructions)},
            "inferenceConfig": {"textInferenceConfig": {"temperature": 0.3, "maxTokens": 512}},
        },
    }
    params = {
        "input": {"text": question},
        "retrieveAndGenerateConfiguration": {"type": "KNOWLEDGE_BASE", "knowledgeBaseConfiguration": kb},
    }
    if session_id:
        params["sessionId"] = session_id
    return params


def retrieve_params(question):
    return {
        "knowledgeBaseId": "ABCDEFGHIJ",
        "retrievalQuery": {"text": question},
        "retrievalConfiguration": {"vectorSearchConfiguration": {"numberOfResults": 4}},
    }


def generate_response(text, cited=True, session="s-1"):
    citations = []
    if cited:
        citations = [
            {
                "generatedResponsePart": {"textResponsePart": {"text": text}},
                "retrievedReferences": [
                    {
                        "content": {"text": "El plazo es de 10 días."},
                        "location": {"type": "S3", "s3Location": {"uri": URI}},
                        "metadata": {"x-amz-bedrock-kb-document-page-number": 3.0},
                    }
                ],
            }
        ]
    return {"sessionId": session, "output": {"text": text}, "citations": citations}


def retrieve_response(*scores):
    return {
        "retrievalResults": [
            {
                "content": {"text": f"fragmento {i}"},
                "location": {"type": "S3", "s3Location": {"uri": URI}},
                "score": s,
            }
            for i, s in enumerate(scores)
        ]
    }


def call(runtime, question="¿Plazo?", session_id=None, config_hash=None):
    return ask(
        question, CONFIG, session_id, config_hash,
        agent_runtime=runtime, account_id=ACCOUNT, region=REGION,
    )


def test_ask_returns_answer_with_citations_and_scores(runtime):
    runtime.stubber.add_response("retrieve_and_generate", generate_response("Son 10 días."))
    runtime.stubber.add_response("retrieve", retrieve_response(0.91, 0.4))
    result = call(runtime)
    assert result.answer == "Son 10 días."
    assert result.grounded is True
    assert result.citations[0]["source"] == "reglamento.pdf"
    assert result.citations[0]["page"] == 3
    assert result.session_id == "s-1"
    assert result.config_hash == "abc123"
    assert result.session_reset is False
    assert [r["score"] for r in result.bedrock["retrieved"]] == [0.91, 0.4]
    assert result.bedrock["retrieved"][0]["source"] == "reglamento.pdf"
    assert result.bedrock["retrieved"][0]["text"] == "fragmento 0"
    assert isinstance(result.bedrock["latencyMs"], int)
    assert result.bedrock["request"]["input"] == {"text": "¿Plazo?"}


def test_ask_sends_config_values(runtime):
    # El Stubber falla si los parámetros enviados no coinciden exactamente
    runtime.stubber.add_response("retrieve_and_generate", generate_response("ok"), generate_params("¿Plazo?"))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5), retrieve_params("¿Plazo?"))
    call(runtime)
    runtime.stubber.assert_no_pending_responses()


def test_changed_config_hash_drops_session(runtime):
    runtime.stubber.add_response("retrieve_and_generate", generate_response("ok", session="s-2"), generate_params("¿Plazo?"))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime, session_id="s-1", config_hash="otra")
    assert result.session_reset is True
    assert result.session_id == "s-2"


def test_same_config_hash_keeps_session(runtime):
    runtime.stubber.add_response("retrieve_and_generate", generate_response("ok"), generate_params("¿Plazo?", "s-1"))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime, session_id="s-1", config_hash="abc123")
    assert result.session_reset is False


def test_invalid_session_retries_without_it(runtime):
    runtime.stubber.add_client_error(
        "retrieve_and_generate", "ValidationException", "Session s-1 is not valid.", 400,
        expected_params=generate_params("¿Plazo?", "s-1"),
    )
    runtime.stubber.add_response("retrieve_and_generate", generate_response("ok", session="s-9"), generate_params("¿Plazo?"))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime, session_id="s-1", config_hash="abc123")
    assert result.session_reset is True
    assert result.session_id == "s-9"
    assert "sessionId" not in result.bedrock["request"]


def test_no_info_marker_means_not_grounded(runtime):
    runtime.stubber.add_response("retrieve_and_generate", generate_response(f"{NO_INFO_MARKER} No consta."))
    runtime.stubber.add_response("retrieve", retrieve_response(0.1))
    result = call(runtime)
    assert result.grounded is False
    assert result.citations == []
    assert result.answer == "No consta."


def test_empty_kb_is_not_grounded_not_error(runtime):
    runtime.stubber.add_response("retrieve_and_generate", generate_response("No lo sé.", cited=False))
    runtime.stubber.add_response("retrieve", retrieve_response())
    result = call(runtime)
    assert result.grounded is False
    assert result.citations == []
    assert result.bedrock["retrieved"] == []


def test_retrieve_failure_keeps_answer(runtime):
    runtime.stubber.add_response("retrieve_and_generate", generate_response("Son 10 días."))
    runtime.stubber.add_client_error("retrieve", "ThrottlingException", "Too fast", 429)
    result = call(runtime)
    assert result.answer == "Son 10 días."
    assert result.bedrock["retrieved"] == []


def test_kb_not_found_raises_app_error(runtime):
    runtime.stubber.add_client_error(
        "retrieve_and_generate", "ResourceNotFoundException", "Knowledge base ABCDEFGHIJ not found", 404
    )
    with pytest.raises(AppError) as info:
        call(runtime)
    assert info.value.kind == "knowledge_base"


def test_bedrock_english_no_info_is_translated(runtime):
    runtime.stubber.add_response(
        "retrieve_and_generate",
        generate_response("The model cannot find sufficient information to answer the question.", cited=False),
    )
    runtime.stubber.add_response("retrieve", retrieve_response(0.1))
    result = call(runtime)
    assert result.grounded is False
    assert result.answer == NO_INFO_TEXT


def test_grounded_answer_is_never_translated(runtime):
    text = "The model cannot find sufficient information to answer the question."
    runtime.stubber.add_response("retrieve_and_generate", generate_response(text))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime)
    assert result.grounded is True
    assert result.answer == text


def test_inner_marker_keeps_grounding_and_clean_supports(runtime):
    raw = "Se suspende el préstamo. SIN_RESPALDO: No consta lo del ordenador."
    runtime.stubber.add_response("retrieve_and_generate", generate_response(raw))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime)
    clean = "Se suspende el préstamo. No consta lo del ordenador."
    assert result.grounded is True
    assert result.answer == clean
    assert result.citations[0]["supports"] == [clean]
    assert all(s in result.answer for c in result.citations for s in c["supports"])


def test_retrieved_web_chunk_has_host_and_path_source(runtime):
    web = "https://portal.edu.gva.es/iesperemaria/horaris"
    generated = generate_response("Ver horarios.")
    generated["citations"][0]["retrievedReferences"][0]["location"] = {
        "type": "WEB", "webLocation": {"url": web},
    }
    found = retrieve_response(0.7)
    found["retrievalResults"][0]["location"] = {"type": "WEB", "webLocation": {"url": web}}
    runtime.stubber.add_response("retrieve_and_generate", generated)
    runtime.stubber.add_response("retrieve", found)

    result = call(runtime)

    assert result.grounded is True
    assert result.citations[0]["url"] == web
    assert result.bedrock["retrieved"][0]["source"] == "portal.edu.gva.es/iesperemaria/horaris"
