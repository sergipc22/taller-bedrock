import json

from aula.naming import DOCS_BUCKET, KB_ROLE
from aula.policy import kb_role_policy, kb_role_trust, student_policy

ACC = "452654868747"
REG = "eu-central-1"


def _stmts():
    return student_policy(ACC, REG)["Statement"]


def test_denies_opensearch_serverless():
    denied = [a for s in _stmts() if s["Effect"] == "Deny" for a in s.get("Action", [])]
    assert "aoss:*" in denied
    assert "iam:CreateRole" in denied


def test_passrole_only_kb_role():
    allows = [s for s in _stmts() if s["Effect"] == "Allow" and "iam:PassRole" in s.get("Action", [])]
    assert len(allows) == 1
    assert allows[0]["Resource"] == f"arn:aws:iam::{ACC}:role/{KB_ROLE}"


def test_s3_scoped_to_username_prefix():
    s = _stmts()
    lst = next(x for x in s if "s3:ListBucket" in x.get("Action", []))
    assert lst["Resource"] == f"arn:aws:s3:::{DOCS_BUCKET}"
    assert set(lst["Condition"]["StringLike"]["s3:prefix"]) == {"", "${aws:username}/", "${aws:username}/*"}
    obj = next(x for x in s if "s3:PutObject" in x.get("Action", []))
    assert obj["Resource"] == f"arn:aws:s3:::{DOCS_BUCKET}/${{aws:username}}/*"
    flat = json.dumps(s)
    assert "s3:*" not in flat


def test_region_locked():
    deny = next(x for x in _stmts() if "NotAction" in x)
    assert deny["Effect"] == "Deny"
    assert deny["Condition"]["StringNotEquals"]["aws:RequestedRegion"] == REG
    assert "iam:*" in deny["NotAction"]


def test_allows_both_kb_types():
    allowed = [a for s in _stmts() if s["Effect"] == "Allow" for a in s.get("Action", [])]
    assert "bedrock:*" in allowed and "s3vectors:*" in allowed


def test_policy_is_valid_json_under_6144_chars():
    text = json.dumps(student_policy(ACC, REG), separators=(",", ":"))
    assert len(text) < 6144
    json.loads(text)


def test_kb_role_trust_and_policy():
    t = kb_role_trust(ACC)["Statement"][0]
    assert t["Principal"]["Service"] == "bedrock.amazonaws.com"
    assert t["Condition"]["StringEquals"]["aws:SourceAccount"] == ACC
    assert t["Condition"]["ArnLike"]["aws:SourceArn"] == f"arn:aws:bedrock:{REG}:{ACC}:knowledge-base/*"
    p = json.dumps(kb_role_policy(ACC, REG))
    assert "amazon.titan-embed-text-v2:0" in p
    assert f"arn:aws:s3vectors:{REG}:{ACC}:bucket/*" in p
