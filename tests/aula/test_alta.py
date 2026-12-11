import json
import stat

import pytest

from aula import alta
from aula.naming import DOCS_BUCKET, KB_ROLE, PERMANENT_TAG, group_name, user_name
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


def test_bucket_and_role_tagged_permanent():
    _, iam, s3 = run(1)
    k, v = PERMANENT_TAG
    assert {"Key": k, "Value": v} in s3.buckets[DOCS_BUCKET]["tags"]
    assert {"Key": k, "Value": v} in iam.roles[KB_ROLE]["tags"]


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
