import boto3
import pytest


def test_guard_blocks_real_calls():
    sts = boto3.client("sts")
    with pytest.raises(RuntimeError, match="llamar a AWS"):
        sts.get_caller_identity()
