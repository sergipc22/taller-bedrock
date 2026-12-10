from taller.models import model_arn


def test_model_arn_inference_profile():
    assert (
        model_arn("eu.amazon.nova-lite-v1:0", "eu-central-1", "452654868747")
        == "arn:aws:bedrock:eu-central-1:452654868747:inference-profile/eu.amazon.nova-lite-v1:0"
    )


def test_model_arn_foundation_model():
    assert (
        model_arn("amazon.nova-lite-v1:0", "eu-central-1", "452654868747")
        == "arn:aws:bedrock:eu-central-1::foundation-model/amazon.nova-lite-v1:0"
    )
