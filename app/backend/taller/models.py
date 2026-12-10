# Prefijos de los perfiles de inferencia entre regiones.
INFERENCE_PROFILE_PREFIXES = ("eu.", "us.", "apac.", "global.")


def model_arn(model_id: str, region: str, account_id: str) -> str:
    """ARN que pide RetrieveAndGenerate: los perfiles de inferencia llevan la
    cuenta; los modelos base, no."""
    if model_id.startswith(INFERENCE_PROFILE_PREFIXES):
        return f"arn:aws:bedrock:{region}:{account_id}:inference-profile/{model_id}"
    return f"arn:aws:bedrock:{region}::foundation-model/{model_id}"
