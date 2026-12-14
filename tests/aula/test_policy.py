import json

import pytest

from aula.naming import DOCS_BUCKET, EXAMPLE_DOCS_PREFIX, EXAMPLE_KB_ROLE, EXAMPLE_VECTOR_BUCKET, KB_ROLE_PREFIX, PERMANENT_TAG, kb_role_name
from aula.policy import EMBED_MODEL, example_kb_role_policy, kb_role_policy, kb_role_trust, student_policy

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
    assert allows[0]["Resource"] == f"arn:aws:iam::{ACC}:role/taller-bedrock-kb-${{aws:username}}"
    assert allows[0]["Condition"]["StringEquals"]["iam:PassedToService"] == "bedrock.amazonaws.com"


def test_s3_scoped_to_username_prefix():
    s = _stmts()
    lst = next(x for x in s if x.get("Sid") == "ListarSuCarpeta")
    assert lst["Resource"] == f"arn:aws:s3:::{DOCS_BUCKET}"
    assert set(lst["Condition"]["StringLike"]["s3:prefix"]) == {"${aws:username}/", "${aws:username}/*"}
    obj = next(x for x in s if "s3:PutObject" in x.get("Action", []))
    assert obj["Resource"] == f"arn:aws:s3:::{DOCS_BUCKET}/${{aws:username}}/*"
    flat = json.dumps(s)
    assert "s3:*" not in flat


def test_root_listing_requires_delimiter():
    root = next(x for x in _stmts() if x.get("Sid") == "ListarRaiz")
    assert root["Condition"]["StringEquals"] == {"s3:delimiter": ["/"]}
    # prefix opcional: los clientes que no lo envían (CLI sin --prefix, consola) también listan la raíz
    assert root["Condition"]["StringEqualsIfExists"] == {"s3:prefix": [""]}
    # ningún otro permiso de listado admite el prefijo vacío
    for x in _stmts():
        if x.get("Sid") != "ListarRaiz" and "s3:ListBucket" in x.get("Action", []):
            assert "" not in x["Condition"]["StringLike"]["s3:prefix"]


def test_denies_invocation_logging_changes():
    denied = [a for s in _stmts() if s["Effect"] == "Deny" for a in s.get("Action", [])]
    assert "bedrock:PutModelInvocationLoggingConfiguration" in denied
    assert "bedrock:DeleteModelInvocationLoggingConfiguration" in denied


def test_region_lock_allows_nova_inference_profiles():
    deny = next(x for x in _stmts() if "NotAction" in x)
    assert deny["Condition"]["ArnNotLike"] == {
        "bedrock:InferenceProfileArn": f"arn:aws:bedrock:{REG}:{ACC}:inference-profile/eu.amazon.nova-*"
    }


def test_region_locked():
    deny = next(x for x in _stmts() if "NotAction" in x)
    assert deny["Effect"] == "Deny"
    assert deny["Condition"]["StringNotEquals"]["aws:RequestedRegion"] == REG
    assert "iam:*" in deny["NotAction"]


def test_allows_both_kb_types():
    allowed = [a for s in _stmts() if s["Effect"] == "Allow" for a in s.get("Action", [])]
    assert "bedrock:*" in allowed and "s3vectors:*" in allowed


def _sid(sid):
    return next(x for x in _stmts() if x.get("Sid") == sid)


def test_protects_permanent_resources_by_tag():
    d = _sid("ProtegerPermanentes")
    assert d["Effect"] == "Deny" and d["Resource"] == "*"
    assert d["Action"] == [
        "bedrock:Delete*", "bedrock:Update*", "bedrock:CreateDataSource",
        "bedrock:StartIngestionJob", "bedrock:StopIngestionJob", "bedrock:*KnowledgeBaseDocuments",
    ]
    assert d["Condition"] == {"StringEquals": {f"aws:ResourceTag/{PERMANENT_TAG[0]}": PERMANENT_TAG[1]}}
    assert d["Condition"] == {"StringEquals": {"aws:ResourceTag/taller": "permanente"}}


def test_permanent_tag_key_is_reserved():
    d = _sid("EtiquetaTallerReservada")
    assert d["Effect"] == "Deny" and d["Resource"] == "*"
    assert d["Action"] == [
        "bedrock:TagResource", "bedrock:UntagResource",
        "s3vectors:TagResource", "s3vectors:UntagResource",
        "bedrock:CreateKnowledgeBase", "s3vectors:CreateVectorBucket", "s3vectors:CreateIndex",
    ]
    assert d["Condition"] == {"ForAnyValue:StringEqualsIgnoreCase": {"aws:TagKeys": [PERMANENT_TAG[0]]}}


def test_example_vector_bucket_is_denied():
    d = _sid("ProtegerVectoresEjemplo")
    arn = f"arn:aws:s3vectors:{REG}:{ACC}:bucket/{EXAMPLE_VECTOR_BUCKET}"
    assert d["Effect"] == "Deny" and d["Action"] == ["s3vectors:*"]
    assert d["Resource"] == [arn, f"{arn}/*"]
    assert "Condition" not in d


def test_kb_role_cannot_touch_example_vector_bucket():
    d = next(x for x in kb_role_policy(ACC, REG, "u1")["Statement"] if x.get("Sid") == "ProtegerVectoresEjemplo")
    arn = f"arn:aws:s3vectors:{REG}:{ACC}:bucket/{EXAMPLE_VECTOR_BUCKET}"
    assert d["Effect"] == "Deny" and d["Action"] == ["s3vectors:*"]
    assert d["Resource"] == [arn, f"{arn}/*"]
    assert "Condition" not in d


def test_policy_is_valid_json_under_5120_chars():
    text = json.dumps(student_policy(ACC, REG), separators=(",", ":"))
    assert len(text) < 5120
    json.loads(text)


def test_kb_role_trust_and_policy():
    t = kb_role_trust(ACC)["Statement"][0]
    assert t["Principal"]["Service"] == "bedrock.amazonaws.com"
    assert t["Condition"]["StringEquals"]["aws:SourceAccount"] == ACC
    assert t["Condition"]["ArnLike"]["aws:SourceArn"] == f"arn:aws:bedrock:{REG}:{ACC}:knowledge-base/*"
    p = json.dumps(kb_role_policy(ACC, REG, "u1"))
    assert "amazon.titan-embed-text-v2:0" in p
    assert f"arn:aws:s3vectors:{REG}:{ACC}:bucket/*" in p


def test_kb_role_scoped_to_own_folder():
    st = kb_role_policy(ACC, REG, "u1")["Statement"]
    get = next(x for x in st if x["Action"] == ["s3:GetObject"])
    assert get["Resource"] == f"arn:aws:s3:::{DOCS_BUCKET}/u1/*"
    lst = next(x for x in st if x["Action"] == ["s3:ListBucket"])
    assert lst["Condition"]["StringLike"]["s3:prefix"] == ["u1/", "u1/*"]
    assert f"arn:aws:s3:::{DOCS_BUCKET}/*" not in json.dumps(st)


def test_kb_role_name_limit():
    assert kb_role_name("taller-s1-alumno01") == "taller-bedrock-kb-taller-s1-alumno01"
    with pytest.raises(ValueError):
        kb_role_name("x" * 60)


def test_example_kb_role_policy_statements():
    st = example_kb_role_policy(ACC, REG)["Statement"]
    own = {"StringEquals": {"aws:ResourceAccount": ACC}}
    vec = f"arn:aws:s3vectors:{REG}:{ACC}:bucket/{EXAMPLE_VECTOR_BUCKET}"
    assert st == [
        {"Effect": "Allow", "Action": ["s3:GetObject"],
         "Resource": f"arn:aws:s3:::{DOCS_BUCKET}/{EXAMPLE_DOCS_PREFIX}*", "Condition": own},
        {"Effect": "Allow", "Action": ["s3:ListBucket"], "Resource": f"arn:aws:s3:::{DOCS_BUCKET}",
         "Condition": {"StringLike": {"s3:prefix": [EXAMPLE_DOCS_PREFIX, EXAMPLE_DOCS_PREFIX + "*"]}, **own}},
        {"Effect": "Allow", "Action": ["bedrock:InvokeModel"],
         "Resource": f"arn:aws:bedrock:{REG}::foundation-model/{EMBED_MODEL}"},
        {"Effect": "Allow", "Action": ["s3vectors:*"], "Resource": [vec, f"{vec}/*"]},
    ]
    assert not any(x["Effect"] == "Deny" for x in st)
    assert f"arn:aws:s3vectors:{REG}:{ACC}:bucket/*" not in json.dumps(st)


def test_example_kb_role_is_outside_student_reach():
    import fnmatch
    assert not EXAMPLE_KB_ROLE.startswith(KB_ROLE_PREFIX)
    pr = next(x for x in _stmts() if "iam:PassRole" in x.get("Action", []))["Resource"]
    arn = f"arn:aws:iam::{ACC}:role/{EXAMPLE_KB_ROLE}"
    assert not fnmatch.fnmatchcase(arn, pr.replace("${aws:username}", "*"))


def _stmt(sid):
    return next(s for s in _stmts() if s.get("Sid") == sid)


def test_lectura_consola_quita_avisos_rojos():
    assert _stmt("LecturaConsola") == {
        "Sid": "LecturaConsola",
        "Effect": "Allow",
        "Action": ["lambda:ListFunctions", "cloudwatch:GetMetricData"],
        "Resource": "*",
    }
    assert _stmt("VersionadoBucket") == {
        "Sid": "VersionadoBucket",
        "Effect": "Allow",
        "Action": ["s3:GetBucketVersioning"],
        "Resource": f"arn:aws:s3:::{DOCS_BUCKET}",
    }


def test_guardrails_solo_se_prohiben_las_escrituras():
    prohibido = _stmt("Prohibido")["Action"]
    escrituras = [
        "bedrock:CreateGuardrail",
        "bedrock:CreateGuardrailVersion",
        "bedrock:UpdateGuardrail",
        "bedrock:DeleteGuardrail",
    ]
    assert [a for a in prohibido if "Guardrail" in a] == escrituras
    assert "bedrock:*Guardrail*" not in prohibido


def test_ningun_deny_bloquea_lectura_ni_aplicacion_de_guardrails():
    from fnmatch import fnmatchcase

    for s in _stmts():
        if s["Effect"] != "Deny" or "Action" not in s:
            continue  # los Deny con NotAction (bloqueo de región) no listan acciones
        for patron in s["Action"]:
            for accion in ("bedrock:ListGuardrails", "bedrock:GetGuardrail", "bedrock:ApplyGuardrail"):
                assert not fnmatchcase(accion, patron), f"{s['Sid']}: {patron} bloquea {accion}"
