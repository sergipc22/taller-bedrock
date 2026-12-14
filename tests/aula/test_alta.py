import json
import stat
from html import escape

import pytest

from aula import alta
from aula.naming import DOCS_BUCKET, PERMANENT_TAG, SESSION_TAG_KEY, group_name, kb_role_name, user_name
from aula.alta import StudentCredentials, new_password, provision
from fakes import FakeIam, FakeS3, FakeSts


def run(n=3, iam=None, s3=None):
    iam, s3 = iam or FakeIam(), s3 or FakeS3()
    return provision("s1", n, iam=iam, s3=s3, sts=FakeSts()), iam, s3


def test_creates_n_users_in_group():
    creds, iam, s3 = run(3)
    assert [c.user for c in creds] == [user_name("s1", i) for i in (1, 2, 3)]
    assert iam.groups[group_name("s1")]["members"] == {c.user for c in creds}
    assert all(c.password and c.access_key_id and c.secret_access_key for c in creds)
    assert all(iam.profiles[c.user][1] is False for c in creds)
    assert (DOCS_BUCKET, "taller-s1-alumno01/") in s3.objects
    assert creds[0].s3_prefix == f"s3://{DOCS_BUCKET}/taller-s1-alumno01/"
    assert s3.buckets[DOCS_BUCKET]["pab"] == {
        "BlockPublicAcls": True, "IgnorePublicAcls": True,
        "BlockPublicPolicy": True, "RestrictPublicBuckets": True,
    }


def test_idempotent_second_run_creates_nothing_new():
    _, iam, s3 = run(2)
    keys, profiles = list(iam.keys), dict(iam.profiles)
    creds, _, _ = run(2, iam, s3)
    assert iam.keys == keys and iam.profiles == profiles
    assert all(not c.access_key_id and not c.password for c in creds)


def test_bucket_permanent_roles_session_tagged():
    creds, iam, s3 = run(2)
    k, v = PERMANENT_TAG
    assert {"Key": k, "Value": v} in s3.buckets[DOCS_BUCKET]["tags"]
    for c in creds:
        role = iam.roles[kb_role_name(c.user)]
        assert role["tags"] == [{"Key": SESSION_TAG_KEY, "Value": "s1"}]
        assert c.kb_role == kb_role_name(c.user)
        pol = json.loads(role["policies"]["kb-permisos"])
        assert f"{DOCS_BUCKET}/{c.user}/*" in json.dumps(pol)


def test_partial_failure_keeps_credentials_and_rerun_repairs(tmp_path):
    iam, s3 = FakeIam(fail_key_on=2), FakeS3()
    collected = []
    with pytest.raises(RuntimeError):
        provision("s1", 3, iam=iam, s3=s3, sts=FakeSts(), collected=collected)
    assert collected[0].access_key_id and collected[0].password
    assert collected[1].password and not collected[1].access_key_id
    path = alta.write_sheet(tmp_path, "s1", collected)
    html = path.read_text()
    assert collected[0].access_key_id in html and escape(collected[0].password) in html
    # reintento: repara al usuario 2 sin tocar la contraseña ni la clave del 1
    keys_before = list(iam.keys)
    creds = provision("s1", 3, iam=iam, s3=s3, sts=FakeSts())
    assert creds[0].access_key_id == "" and creds[0].password == ""
    assert creds[1].access_key_id and creds[1].password == ""
    assert creds[2].access_key_id and creds[2].password
    assert iam.keys[: len(keys_before)] == keys_before
    assert sorted(set(iam.keys)) == sorted(c.user for c in creds)


def test_wrong_account_aborts():
    with pytest.raises(SystemExit):
        provision("s1", 1, iam=FakeIam(), s3=FakeS3(), sts=FakeSts("111111111111"))


def test_password_has_all_classes():
    for _ in range(200):
        p = new_password()
        assert len(p) == 16
        assert any(c.isupper() for c in p) and any(c.islower() for c in p)
        assert any(c.isdigit() for c in p) and any(not c.isalnum() for c in p)


def test_output_file_mode_600(tmp_path):
    creds = [StudentCredentials("u", "p", "AK", "SK", "s3://b/u/")]
    path = alta.write_sheet(tmp_path / "salida", "s1", creds)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert path.name == "hojas.html"


def test_main_does_not_print_secrets(capsys, monkeypatch, tmp_path):
    iam, s3 = FakeIam(), FakeS3()
    monkeypatch.setattr(alta, "make_clients", lambda profile: (iam, s3, FakeSts()))
    monkeypatch.setattr(alta, "OUT_DIR", tmp_path)
    alta.main(["--sesion", "s1", "--alumnos", "2"])
    out = capsys.readouterr().out
    assert "AKIAFAKE" not in out and iam.profiles["taller-s1-alumno01"][0] not in out
    assert "2" in out and (tmp_path / "s1" / "hojas.html").exists()


@pytest.mark.parametrize("bad", ["../x", "A b", ""])
def test_rejects_bad_session(bad):
    with pytest.raises(SystemExit):
        alta.main(["--sesion", bad, "--alumnos", "1"])


def test_session_max_30_keeps_role_name_within_iam_limit():
    sesion = "a" * 30
    assert len(kb_role_name(user_name(sesion, 99))) == 64
    from aula.naming import valid_session
    assert valid_session(sesion) and not valid_session("a" * 31)
    with pytest.raises(SystemExit):
        alta.main(["--sesion", "a" * 31, "--alumnos", "1"])
