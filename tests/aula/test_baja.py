import pytest

from aula import baja
from aula.baja import Clients, execute, plan_cleanup
from aula.naming import DOCS_BUCKET, EXAMPLE_KB_ROLE, EXAMPLE_VECTOR_BUCKET, PERMANENT_TAG, SESSION_TAG_KEY, kb_role_name, user_name
from aula.alta import provision
from fakes import FakeBedrockAgent, FakeIam, FakeS3, FakeS3Vectors, FakeSts

PERM = {PERMANENT_TAG[0]: PERMANENT_TAG[1]}
PERM_BUCKET = "kb-permanente"


def world(sessions=("s1",), alumnos=2, **kw):
    """Cuenta con las sesiones dadas, una KB permanente y KBs de alumnos."""
    log = []
    iam, s3 = FakeIam(log=log, **kw.get("iam", {})), FakeS3(log=log, **kw.get("s3", {}))
    agent = FakeBedrockAgent(log=log, **kw.get("agent", {}))
    vec = FakeS3Vectors(log=log)
    for s in sessions:
        provision(s, alumnos, iam=iam, s3=s3, sts=FakeSts())
    # KB permanente con su vector bucket (etiquetado y referenciado por la KB)
    vec.add_bucket(PERM_BUCKET, tags=PERM, indexes=("perm-idx",))
    agent.add_kb("PERM", tags=PERM, storage={
        "type": "S3_VECTORS",
        "s3VectorsConfiguration": {
            "vectorBucketArn": vec.buckets[PERM_BUCKET]["arn"],
            "indexArn": vec.buckets[PERM_BUCKET]["indexes"]["perm-idx"]}})
    # KB de alumno con S3 Vectors y KB gestionada
    vec.add_bucket("alumno-vec", indexes=("i1", "i2"))
    agent.add_kb("ALU1", sources=("a", "b"), storage={
        "type": "S3_VECTORS",
        "s3VectorsConfiguration": {
            "vectorBucketArn": vec.buckets["alumno-vec"]["arn"],
            "indexArn": vec.buckets["alumno-vec"]["indexes"]["i1"]}})
    agent.add_kb("ALU2", sources=("c",))
    clients = Clients(iam=iam, s3=s3, bedrock_agent=agent, s3vectors=vec, sts=FakeSts())
    return clients, log


def plan(c, session="s1"):
    return plan_cleanup(session, iam=c.iam, s3=c.s3, bedrock_agent=c.bedrock_agent, s3vectors=c.s3vectors)


def test_plan_excludes_permanent_kb_and_its_vector_bucket():
    c, _ = world()
    p = plan(c)
    assert sorted(k.id for k in p.kbs) == ["ALU1", "ALU2"]
    assert sorted(len(k.data_sources) for k in p.kbs) == [1, 2]
    assert p.vector_buckets == ["alumno-vec"]
    assert sorted(p.indexes) == [("alumno-vec", "i1"), ("alumno-vec", "i2")]
    assert PERM_BUCKET not in p.vector_buckets


def test_plan_excludes_untagged_bucket_used_by_permanent_kb():
    # El bucket de la KB permanente se excluye aunque no tenga etiqueta
    c, _ = world()
    c.s3vectors.buckets[PERM_BUCKET]["tags"] = {}
    assert plan(c).vector_buckets == ["alumno-vec"]


def test_plan_only_session_users():
    c, _ = world(sessions=("s1", "s2"))
    p = plan(c, "s1")
    assert sorted(u.name for u in p.users) == [user_name("s1", 1), user_name("s1", 2)]
    assert p.group == "taller-s1"
    assert sorted(r.name for r in p.roles) == [kb_role_name(user_name("s1", i)) for i in (1, 2)]
    assert all(k.startswith("taller-s1-") for k in p.objects)
    assert len(p.objects) == 2
    assert all(u.access_keys == 1 and u.login_profile for u in p.users)


def test_plan_ignores_role_of_other_session_tag():
    c, _ = world()
    role = kb_role_name(user_name("s1", 1))
    c.iam.roles[role]["tags"] = [{"Key": SESSION_TAG_KEY, "Value": "otra"}]
    assert [r.name for r in plan(c).roles] == [kb_role_name(user_name("s1", 2))]


def test_plan_only_reads():
    c, log = world()
    log.clear()
    plan(c)
    assert [op for op, _ in log if op != "kb.get_knowledge_base"] == []


def test_requires_typed_confirmation(monkeypatch, capsys):
    c, log = world()
    monkeypatch.setattr(baja, "make_clients", lambda profile: c)
    monkeypatch.setattr("builtins.input", lambda *a: "si")
    log.clear()
    baja.main(["--sesion", "s1"])
    assert [op for op, _ in log if op != "kb.get_knowledge_base"] == []
    assert "Abortado" in capsys.readouterr().out


def test_borrar_executes(monkeypatch, capsys):
    c, _ = world()
    monkeypatch.setattr(baja, "make_clients", lambda profile: c)
    monkeypatch.setattr("builtins.input", lambda *a: "BORRAR")
    monkeypatch.setattr(baja, "WAIT_INTERVAL", 0)
    baja.main(["--sesion", "s1"])
    assert not plan(c).has_work
    out = capsys.readouterr().out
    assert "(KBs): 2" in out


def test_wrong_account_aborts_without_reading(monkeypatch):
    c, log = world()
    c.sts.account = "111111111111"
    monkeypatch.setattr(baja, "make_clients", lambda profile: c)
    monkeypatch.setattr("builtins.input", lambda *a: "BORRAR")
    log.clear()
    with pytest.raises(SystemExit):
        baja.main(["--sesion", "s1"])
    assert log == []


def test_execute_order_kb_before_vector_bucket():
    c, log = world()
    report = execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    assert report.failures == []
    ops = [op for op, _ in log]
    first = {}
    for i, op in enumerate(ops):
        first.setdefault(op, i)
    order = ["kb.delete_data_source", "kb.delete_knowledge_base", "s3v.delete_index",
             "s3v.delete_vector_bucket", "s3.delete_object", "iam.delete_access_key",
             "iam.delete_login_profile", "iam.remove_user_from_group", "iam.delete_user",
             "iam.delete_role_policy", "iam.delete_role", "iam.delete_group_policy",
             "iam.delete_group"]
    assert [first[o] for o in order] == sorted(first[o] for o in order)
    # nada queda de la sesión, y lo permanente sigue ahí
    assert list(c.bedrock_agent.kbs) == ["PERM"]
    assert list(c.s3vectors.buckets) == [PERM_BUCKET]
    assert c.iam.users == {} and c.iam.groups == {} and c.iam.roles == {}
    assert not any(k.startswith("taller-s1-") for _, k in c.s3.objects)


def test_execute_waits_for_kb_deletion():
    c, log = world(agent={"lingering": 3})
    sleeps = []
    p = plan(c)
    log.clear()
    report = execute(p, clients=c, poll_interval=1, sleep=sleeps.append)
    assert report.failures == []
    assert len(sleeps) >= 3
    assert log.index(("kb.delete_knowledge_base", "ALU1")) < log.index(("s3v.delete_index", "alumno-vec"))


def test_kb_deletion_timeout_is_failure_not_hang():
    c, _ = world(agent={"lingering": 10**6})
    t = [0]

    def sleep(s):
        t[0] += s

    report = execute(plan(c), clients=c, poll_interval=5, wait_timeout=20, sleep=sleep,
                     clock=lambda: t[0])
    assert any("esperando" in what for what, _ in report.failures)
    assert t[0] <= 25


def test_failure_continues_and_is_reported():
    c, _ = world(iam={"fail_delete_user": [user_name("s1", 1)]}, agent={"fail_ds": ["a"]})
    report = execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    whats = [w for w, _ in report.failures]
    assert any("a" in w and "fuente" in w for w in whats)
    assert any(user_name("s1", 1) in w for w in whats)
    # siguió con lo demás
    assert user_name("s1", 2) not in c.iam.users
    assert not any(k.startswith("taller-s1-") for _, k in c.s3.objects)
    assert "PERM" in c.bedrock_agent.kbs


def test_second_run_finds_nothing():
    c, _ = world()
    execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    p2 = plan(c)
    assert not p2.has_work
    assert execute(p2, clients=c, poll_interval=0, sleep=lambda s: None).failures == []


def test_never_touches_other_session_docs_bucket_or_permanent():
    c, _ = world(sessions=("s1", "s2"))
    c.s3.put_bucket_tagging(Bucket=DOCS_BUCKET, Tagging={"TagSet": []})
    execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    assert DOCS_BUCKET in c.s3.buckets
    assert user_name("s2", 1) in c.iam.users and "taller-s2" in c.iam.groups
    assert kb_role_name(user_name("s2", 1)) in c.iam.roles
    assert (DOCS_BUCKET, "taller-s2-alumno01/") in c.s3.objects


def test_unreadable_tags_are_skipped_not_deleted():
    c, _ = world()

    def boom(resourceArn):
        raise RuntimeError("sin permiso")

    c.s3vectors.list_tags_for_resource = boom
    p = plan(c)
    assert p.vector_buckets == [] and p.indexes == []
    assert p.warnings


def test_main_does_not_print_secrets(monkeypatch, capsys):
    c, _ = world()
    pw = c.iam.profiles[user_name("s1", 1)][0]
    monkeypatch.setattr(baja, "make_clients", lambda profile: c)
    monkeypatch.setattr("builtins.input", lambda *a: "BORRAR")
    monkeypatch.setattr(baja, "WAIT_INTERVAL", 0)
    baja.main(["--sesion", "s1"])
    out = capsys.readouterr().out
    assert pw not in out and "AKIAFAKE" not in out


# --- ronda de correcciones 1 ---

def test_kb_without_tags_field_is_planned_not_skipped():
    c, _ = world(agent={"omit_tags": True})
    p = plan(c)
    assert sorted(k.id for k in p.kbs) == ["ALU1", "ALU2"]
    assert p.warnings == []
    assert p.vector_buckets == ["alumno-vec"]


def test_permanent_kb_with_only_index_arn_protects_its_bucket():
    c, _ = world()
    vec = c.s3vectors
    c.bedrock_agent.kbs["PERM"]["storage"] = {
        "type": "S3_VECTORS",
        "s3VectorsConfiguration": {"indexArn": vec.buckets[PERM_BUCKET]["indexes"]["perm-idx"]}}
    vec.buckets[PERM_BUCKET]["tags"] = {}  # ni etiqueta: solo la protege el indexArn
    p = plan(c)
    assert p.vector_buckets == ["alumno-vec"]
    assert all(b != PERM_BUCKET for b, _ in p.indexes)


def test_bucket_with_a_protected_index_is_never_planned():
    c, _ = world()
    # un índice protegido dentro de un bucket sin etiquetar, junto a otro índice
    c.s3vectors.add_bucket("mixto", indexes=("a", "b"))
    c.bedrock_agent.kbs["PERM"]["storage"] = {"s3VectorsConfiguration": {
        "indexArn": c.s3vectors.buckets["mixto"]["indexes"]["a"]}}
    c.s3vectors.buckets[PERM_BUCKET]["tags"] = {}
    p = plan(c)
    assert "mixto" not in p.vector_buckets and all(b != "mixto" for b, _ in p.indexes)


def test_data_source_set_to_retain_before_delete_and_waited():
    c, log = world()
    report = execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    assert report.failures == []
    assert set(c.bedrock_agent.policy_at_delete.values()) == {"RETAIN"}
    assert len(c.bedrock_agent.policy_at_delete) == 3
    ops = [op for op, _ in log]
    assert ops.index("kb.update_data_source") < ops.index("kb.delete_data_source")
    # las KBs se borran solo cuando ya no quedan fuentes (el fake lanza Conflict si no)
    assert not any(w.startswith("KB ") for w, _ in report.failures)


def test_data_source_delete_unsuccessful_is_immediate_failure():
    c, log = world(agent={"stuck_ds": ["c"]})
    report = execute(plan(c), clients=c, poll_interval=1, sleep=lambda s: None)
    assert any("DELETE_UNSUCCESSFUL" in err for _, err in report.failures)
    assert ("kb.delete_knowledge_base", "ALU2") not in log  # bloqueada por su fuente
    assert ("kb.delete_knowledge_base", "ALU1") in log      # las demás siguen


def test_all_kb_deletes_issued_before_polling_and_shared_deadline():
    c, log = world(agent={"lingering": 2})
    c.bedrock_agent.add_kb("ALU3", sources=())
    sleeps = []
    p = plan(c)
    log.clear()
    report = execute(p, clients=c, poll_interval=1, sleep=sleeps.append)
    assert report.failures == []
    kb_deletes = [i for i, (op, _) in enumerate(log) if op == "kb.delete_knowledge_base"]
    assert len(kb_deletes) == 3 and kb_deletes == list(range(kb_deletes[0], kb_deletes[0] + 3))
    # ningún sondeo de KB antes de la última orden de borrado
    gets_after_plan = [i for i, (op, _) in enumerate(log) if op == "kb.get_knowledge_base"]
    assert all(i > kb_deletes[-1] for i in gets_after_plan)
    # espera ~lingering (2) rondas, no lingering x nKBs
    assert len(sleeps) <= 4


def test_kb_delete_unsuccessful_is_immediate_failure():
    c, _ = world(agent={"stuck_kb": ["ALU1"]})
    t = [0]
    report = execute(plan(c), clients=c, poll_interval=5, wait_timeout=1000,
                     sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0])
    assert any("ALU1" in w and "DELETE_UNSUCCESSFUL" in e for w, e in report.failures)
    assert t[0] < 1000
    assert "ALU2" not in c.bedrock_agent.kbs


def test_objects_found_even_if_user_already_deleted():
    c, _ = world(sessions=("s1", "s10"))
    for k in [(DOCS_BUCKET, "taller-s1-alumno01/doc.pdf"), (DOCS_BUCKET, "otro/x")]:
        c.s3.objects.add(k)
    del c.iam.users[user_name("s1", 1)]
    c.iam.groups["taller-s1"]["members"].discard(user_name("s1", 1))
    c.iam.profiles.pop(user_name("s1", 1))
    p = plan(c)
    assert "taller-s1-alumno01/doc.pdf" in p.objects
    assert "otro/x" not in p.objects and not any("s10" in k for k in p.objects)
    execute(p, clients=c, poll_interval=0, sleep=lambda s: None)
    assert (DOCS_BUCKET, "taller-s1-alumno01/doc.pdf") not in c.s3.objects
    assert (DOCS_BUCKET, "otro/x") in c.s3.objects
    assert (DOCS_BUCKET, "taller-s10-alumno01/") in c.s3.objects


def test_managed_kb_source_skips_retain_and_is_fully_deleted():
    c, _ = world()
    c.bedrock_agent.add_kb("MAN", sources=("m",), managed=True)
    report = execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    assert report.failures == []
    assert "MAN" not in c.bedrock_agent.kbs
    assert c.bedrock_agent.policy_at_delete[("MAN", "m")] == "DELETE"
    assert not any("RETAIN" in w for w in report.deleted)


def test_failed_retain_still_attempts_delete_and_reports():
    c, _ = world()

    def boom(**kw):
        raise RuntimeError("rechazado")

    c.bedrock_agent.update_data_source = boom
    report = execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    assert any("RETAIN" in w for w, _ in report.failures)
    assert "ALU2" not in c.bedrock_agent.kbs  # el borrado se intentó y la KB cayó


def test_retain_update_echoes_optional_fields():
    c, _ = world()
    extra = {"description": "d", "vectorIngestionConfiguration": {"x": 1},
             "serverSideEncryptionConfiguration": {"kmsKeyArn": "k"}}
    c.bedrock_agent.add_kb("EXT", sources=("e",), extra=extra)
    execute(plan(c), clients=c, poll_interval=0, sleep=lambda s: None)
    call = next(u for u in c.bedrock_agent.update_calls if u["name"] == "fuente-e")
    assert {k: call[k] for k in extra} == extra and call["dataDeletionPolicy"] == "RETAIN"


def test_plan_never_deletes_example_vector_bucket_even_without_permanent_kb():
    c, _ = world()
    c.bedrock_agent.kbs.pop("PERM", None)  # sin KB permanente que lo proteja
    c.s3vectors.add_bucket(EXAMPLE_VECTOR_BUCKET, indexes=("ej-idx",))  # y sin etiqueta
    p = plan(c)
    assert EXAMPLE_VECTOR_BUCKET not in p.vector_buckets
    assert all(b != EXAMPLE_VECTOR_BUCKET for b, _ in p.indexes)
    assert p.vector_buckets == ["alumno-vec"]  # la guarda no excluye de más


def test_plan_never_deletes_example_kb_role():
    c, _ = world()
    c.iam.create_role(RoleName=EXAMPLE_KB_ROLE, AssumeRolePolicyDocument="{}",
                      Tags=[{"Key": SESSION_TAG_KEY, "Value": "s1"}])  # aunque lleve la etiqueta de sesión
    p = plan(c)
    assert EXAMPLE_KB_ROLE not in [r.name for r in p.roles]


def test_plan_text_warns_kbs_and_vector_buckets_are_account_wide():
    from aula.baja import CleanupPlan, format_plan

    text = format_plan(CleanupPlan("martes"))

    assert "OJO: las KB y los vector buckets de esta lista son de TODA la cuenta" in text
    assert "No ejecutes baja con otra clase conectada." in text
