from botocore.exceptions import ClientError, NoCredentialsError

from taller.errors import translate_aws_error


def client_error(code, message="mensaje"):
    return ClientError({"Error": {"Code": code, "Message": message}}, "RetrieveAndGenerate")


def test_translate_throttling():
    error = translate_aws_error(client_error("ThrottlingException"))

    assert (error.kind, error.status) == ("throttled", 429)


def test_translate_no_credentials():
    error = translate_aws_error(NoCredentialsError())

    assert (error.kind, error.status) == ("credentials", 401)


def test_translate_access_denied():
    error = translate_aws_error(client_error("AccessDeniedException"))

    assert (error.kind, error.status) == ("credentials", 403)


def test_translate_kb_not_found():
    error = translate_aws_error(
        client_error("ResourceNotFoundException", "Knowledge base ABC not found")
    )

    assert (error.kind, error.status) == ("knowledge_base", 404)


def test_translate_model_problem():
    error = translate_aws_error(
        client_error("ValidationException", "The provided model identifier is invalid")
    )

    assert (error.kind, error.status) == ("model", 400)


def test_translate_unknown_keeps_detail():
    error = translate_aws_error(client_error("InternalFailure", "algo raro"))

    assert (error.kind, error.status) == ("unknown", 502)
    assert error.detail is not None
    assert "InternalFailure" in error.detail and "algo raro" in error.detail


def test_credentials_message_says_to_run_arrancar_again():
    for error in (translate_aws_error(NoCredentialsError()), translate_aws_error(client_error("InvalidClientTokenId"))):
        assert "./arrancar" in error.message
        assert ".env" in error.message
