from typing import Literal

from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError

Kind = Literal["config", "credentials", "knowledge_base", "model", "throttled", "unknown"]

BAD_CREDENTIALS = {
    "UnrecognizedClientException",
    "InvalidClientTokenId",
    "InvalidSignatureException",
    "ExpiredTokenException",
}
THROTTLED = {"ThrottlingException", "ServiceQuotaExceededException", "TooManyRequestsException"}


class AppError(Exception):
    """Error ya traducido: el frontend muestra `message` tal cual."""

    def __init__(self, kind: Kind, message: str, status: int, detail: str | None = None):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.status = status
        self.detail = detail


def _credentials(status: int) -> AppError:
    return AppError(
        "credentials",
        "Las credenciales de AWS no son válidas o han caducado: vuelve a copiarlas en el fichero .env y ejecuta ./arrancar otra vez.",
        status,
    )


def translate_aws_error(exc: Exception) -> AppError:
    """Convierte una excepción de boto3 en un error con mensaje en castellano."""
    if isinstance(exc, (NoCredentialsError, PartialCredentialsError)):
        return _credentials(401)

    if isinstance(exc, ClientError):
        code = exc.response.get("Error", {}).get("Code", "")
        message = exc.response.get("Error", {}).get("Message", "")
        lowered = message.lower()

        if code in BAD_CREDENTIALS:
            return _credentials(401)
        if code == "AccessDeniedException":
            return AppError(
                "credentials",
                "Tu usuario de AWS no tiene permiso para esta operación: pide al profesor que revise tus permisos.",
                403,
            )
        if code in THROTTLED:
            return AppError(
                "throttled",
                "AWS está limitando las peticiones: espera unos segundos y vuelve a intentarlo.",
                429,
            )
        if code == "ResourceNotFoundException" and "knowledge base" in lowered:
            return AppError(
                "knowledge_base",
                "No se encuentra la base de conocimiento: revisa «knowledge_base_id» en config.yaml.",
                404,
            )
        if code in ("ValidationException", "ResourceNotFoundException") and (
            "model" in lowered or "arn" in lowered
        ):
            return AppError(
                "model",
                "El modelo no es válido o no está disponible: revisa «modelo» en config.yaml.",
                400,
            )
        return AppError(
            "unknown",
            "AWS ha devuelto un error inesperado: copia el detalle y consúltalo con el profesor.",
            502,
            f"{code}: {message}",
        )

    return AppError(
        "unknown",
        "Ha ocurrido un error inesperado: copia el detalle y consúltalo con el profesor.",
        502,
        f"{type(exc).__name__}: {exc}",
    )
