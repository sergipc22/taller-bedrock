import json

import pytest
from botocore.exceptions import ClientError

from aula import ejemplo
from aula.ejemplo import MAX_POLLS, POLL_SECONDS, ROLE_RETRIES, prepare_example
from aula.naming import (
    DOCS_BUCKET, EXAMPLE_DOCS_PREFIX, EXAMPLE_KB_ROLE, EXAMPLE_VECTOR_BUCKET, PERMANENT_TAG, REGION,
)
from aula.policy import EMBED_MODEL, example_kb_role_policy, kb_role_trust
from fakes import FakeIam, FakeS3, FakeSts

ACC = "452654868747"
TAG_DICT = {PERMANENT_TAG[0]: PERMANENT_TAG[1]}
ROLE_ARN = f"arn:aws:iam::{ACC}:role/{EXAMPLE_KB_ROLE}"
BUCKET_ARN = f"arn:aws:s3vectors:{REGION}:{ACC}:bucket/{EXAMPLE_VECTOR_BUCKET}"
INDEX_ARN = f"{BUCKET_ARN}/index/indice"
INDEX_OK = {
    "dataType": "float32", "dimension": 1024, "distanceMetric": "cosine",
    "metadataConfiguration": {
        "nonFilterableMetadataKeys": ["AMAZON_BEDROCK_TEXT", "AMAZON_BEDROCK_METADATA"]},
}
KB_CONFIG = {
    "type": "VECTOR",
    "vectorKnowledgeBaseConfiguration": {
        "embeddingModelArn": f"arn:aws:bedrock:{REGION}::foundation-model/{EMBED_MODEL}"}}
KB_STORAGE = {"type": "S3_VECTORS", "s3VectorsConfiguration": {"indexArn": INDEX_ARN}}
DS_CONFIG = {
    "type": "S3", "s3Configuration": {
        "bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}", "inclusionPrefixes": [EXAMPLE_DOCS_PREFIX]}}
# Mensaje real de Bedrock mientras el rol recién creado no se ha propagado
ROLE_MSG = ("Bedrock Knowledge Base was unable to assume the given role. "
            "Provide the proper permissions and retry the request.")


def aws_error(code, message, op="Op"):
    return ClientError({"Error": {"Code": code, "Message": message}}, op)


def page(items, token, size, key):
    """Pagina como la API: `nextToken` solo si quedan más elementos."""
    start = int(token or 0)
    if size is None:
        return {key: items}
    resp = {key: items[start:start + size]}
    if start + size < len(items):
        resp["nextToken"] = str(start + size)
    return resp


class FakeVec:
    def __init__(self, page_size=None):
        self.buckets, self.created, self.page_size = {}, [], page_size

    def add_bucket(self, name, indexes=None):
        arn = f"arn:aws:s3vectors:{REGION}:{ACC}:bucket/{name}"
        self.buckets[name] = {"arn": arn, "tags": {}, "indexes": {}}
        for i, cfg in (indexes or {}).items():
            self.buckets[name]["indexes"][i] = {"arn": f"{arn}/index/{i}", **cfg}

    def list_vector_buckets(self, nextToken=None, **kw):
        items = [{"vectorBucketName": n, "vectorBucketArn": b["arn"]} for n, b in self.buckets.items()]
        return page(items, nextToken, self.page_size, "vectorBuckets")

    def create_vector_bucket(self, vectorBucketName, tags=None):
        self.created.append(("bucket", vectorBucketName))
        self.add_bucket(vectorBucketName)
        self.buckets[vectorBucketName]["tags"] = tags

    def list_indexes(self, vectorBucketName, nextToken=None, **kw):
        b = self.buckets[vectorBucketName]
        items = [{"vectorBucketName": vectorBucketName, "indexName": i, "indexArn": v["arn"]}
                 for i, v in b["indexes"].items()]
        return page(items, nextToken, self.page_size, "indexes")

    def get_index(self, vectorBucketName, indexName):
        idx = self.buckets.get(vectorBucketName, {}).get("indexes", {}).get(indexName)
        if idx is None:
            raise aws_error("NotFoundException", "no existe", "GetIndex")
        cfg = {k: v for k, v in idx.items() if k != "arn"}
        return {"index": {"vectorBucketName": vectorBucketName, "indexName": indexName,
                          "indexArn": idx["arn"], **cfg}}

    def create_index(self, vectorBucketName, indexName, **kw):
        self.created.append(("index", indexName))
        b = self.buckets[vectorBucketName]
        b["indexes"][indexName] = {"arn": f"{b['arn']}/index/{indexName}", **kw}


class FakeAgent:
    """`create_errors`: errores que lanza create_knowledge_base, uno por llamada.
    Una KB recién creada pasa `kb_polls` consultas en CREATING y acaba en `kb_final`."""

    def __init__(self, create_errors=(), kb_polls=1, kb_final="ACTIVE", page_size=None,
                 ingest_status="COMPLETE", stats=None, start_error=None):
        self.kbs, self.sources, self.jobs = {}, {}, []
        self.create_errors, self.kb_polls, self.kb_final = list(create_errors), kb_polls, kb_final
        self.page_size, self.ingest_status, self.start_error = page_size, ingest_status, start_error
        self.stats = stats or {"numberOfDocumentsScanned": 3, "numberOfNewDocumentsIndexed": 3,
                               "numberOfModifiedDocumentsIndexed": 0, "numberOfDocumentsFailed": 0}
        self.created = []
        self.create_kb_calls = 0

    def add_kb(self, kb_id, name="taller-ejemplo", *, role=ROLE_ARN, storage=None, tags=None,
               status="ACTIVE"):
        self.kbs[kb_id] = {
            "name": name, "roleArn": role, "knowledgeBaseConfiguration": KB_CONFIG,
            "storageConfiguration": storage or KB_STORAGE,
            "tags": dict(TAG_DICT if tags is None else tags), "status": status, "polls": 0}

    def add_source(self, ds_id, name="documentos", config=None):
        self.sources[ds_id] = {"name": name, "dataSourceConfiguration": config or DS_CONFIG}

    def _arn(self, kb_id):
        return f"arn:aws:bedrock:{REGION}:{ACC}:knowledge-base/{kb_id}"

    def list_knowledge_bases(self, nextToken=None, **kw):
        items = [{"knowledgeBaseId": k, "name": v["name"], "status": v["status"]}
                 for k, v in self.kbs.items()]
        return page(items, nextToken, self.page_size, "knowledgeBaseSummaries")

    def create_knowledge_base(self, **kw):
        self.create_kb_calls += 1
        if self.create_errors:
            raise self.create_errors.pop(0)
        self.created.append("kb")
        self.kbs["KB1"] = {**kw, "status": "CREATING", "polls": self.kb_polls}
        return {"knowledgeBase": {"knowledgeBaseId": "KB1", "status": "CREATING"}}

    def get_knowledge_base(self, knowledgeBaseId):
        kb = self.kbs.get(knowledgeBaseId)
        if kb is None:
            raise aws_error("ResourceNotFoundException", "no existe", "GetKnowledgeBase")
        if kb["status"] == "CREATING":
            kb["polls"] -= 1
            if kb["polls"] < 0:
                kb["status"] = self.kb_final
        return {"knowledgeBase": {
            "knowledgeBaseId": knowledgeBaseId, "name": kb["name"],
            "knowledgeBaseArn": self._arn(knowledgeBaseId), "roleArn": kb["roleArn"],
            "knowledgeBaseConfiguration": kb["knowledgeBaseConfiguration"],
            "storageConfiguration": kb["storageConfiguration"], "status": kb["status"]}}

    def list_tags_for_resource(self, resourceArn):
        for k, v in self.kbs.items():
            if self._arn(k) == resourceArn:
                return {"tags": v["tags"]} if v["tags"] else {}  # sin etiquetas, la API omite el campo
        raise aws_error("ResourceNotFoundException", "no existe", "ListTagsForResource")

    def list_data_sources(self, knowledgeBaseId, nextToken=None, **kw):
        items = [{"knowledgeBaseId": knowledgeBaseId, "dataSourceId": d, "name": v["name"],
                  "status": "AVAILABLE"} for d, v in self.sources.items()]
        return page(items, nextToken, self.page_size, "dataSourceSummaries")

    def get_data_source(self, knowledgeBaseId, dataSourceId):
        v = self.sources[dataSourceId]
        return {"dataSource": {
            "knowledgeBaseId": knowledgeBaseId, "dataSourceId": dataSourceId, "name": v["name"],
            "status": "AVAILABLE", "dataSourceConfiguration": v["dataSourceConfiguration"]}}

    def create_data_source(self, **kw):
        self.created.append("ds")
        self.sources["DS1"] = kw
        return {"dataSource": {"dataSourceId": "DS1"}}

    def start_ingestion_job(self, knowledgeBaseId, dataSourceId):
        if self.start_error:
            raise self.start_error
        self.jobs.append((knowledgeBaseId, dataSourceId))
        return {"ingestionJob": {"ingestionJobId": "J1", "status": "STARTING"}}

    def get_ingestion_job(self, knowledgeBaseId, dataSourceId, ingestionJobId):
        job = {"ingestionJobId": ingestionJobId, "status": self.ingest_status, "statistics": self.stats}
        if self.ingest_status == "FAILED":
            job["failureReasons"] = ["sin permisos"]
        return {"ingestionJob": job}


@pytest.fixture
def docs(tmp_path):
    for n in ("a.pdf", "b.pdf", "notas.md"):
        (tmp_path / n).write_bytes(b"x")
    (tmp_path / "fuentes").mkdir()
    (tmp_path / "fuentes" / "c.pdf").write_bytes(b"x")  # subcarpetas no se suben
    return tmp_path


def docs_s3():
    s3 = FakeS3()
    s3.create_bucket(Bucket=DOCS_BUCKET)  # lo crea aula.alta
    return s3


def run(docs, iam=None, s3=None, vec=None, agent=None, logs=None, sleeps=None):
    iam, s3, vec, agent = iam or FakeIam(), s3 or docs_s3(), vec or FakeVec(), agent or FakeAgent()
    sleeps = [] if sleeps is None else sleeps
    logs = [] if logs is None else logs
    kb = prepare_example(iam=iam, s3=s3, s3vectors=vec, bedrock_agent=agent, account_id=ACC,
                         docs_dir=docs, log=logs.append, sleep=sleeps.append)
    return kb, iam, s3, vec, agent, sleeps


def vec_listo(**index):
    """Vector bucket de ejemplo ya creado, con su índice (por defecto, el correcto)."""
    vec = FakeVec()
    vec.add_bucket(EXAMPLE_VECTOR_BUCKET, indexes={"indice": {**INDEX_OK, **index}})
    return vec


def nothing_created(iam, vec, agent):
    return not iam.roles and not vec.created and not agent.created and not agent.jobs


def test_fresh_account_creates_everything(docs):
    kb, iam, s3, vec, agent, _ = run(docs)
    assert kb == "KB1"
    role = iam.roles[EXAMPLE_KB_ROLE]
    assert json.loads(role["trust"]) == kb_role_trust(ACC)
    assert role["tags"] == [{"Key": PERMANENT_TAG[0], "Value": PERMANENT_TAG[1]}]
    assert json.loads(role["policies"]["kb"]) == example_kb_role_policy(ACC, REGION)
    b = vec.buckets[EXAMPLE_VECTOR_BUCKET]
    assert b["tags"] == TAG_DICT
    idx = b["indexes"]["indice"]
    assert {k: idx[k] for k in INDEX_OK} == INDEX_OK
    k = agent.kbs["KB1"]
    assert k["name"] == "taller-ejemplo" and k["tags"] == TAG_DICT
    assert k["roleArn"] == ROLE_ARN
    assert k["knowledgeBaseConfiguration"] == KB_CONFIG
    assert k["storageConfiguration"] == KB_STORAGE
    ds = agent.sources["DS1"]
    assert ds["name"] == "documentos"
    assert ds["dataSourceConfiguration"] == DS_CONFIG
    assert agent.jobs == [("KB1", "DS1")]


def test_uploads_only_pdfs_under_example_prefix(docs):
    _, _, s3, *_ = run(docs)
    assert s3.objects == {(DOCS_BUCKET, f"{EXAMPLE_DOCS_PREFIX}a.pdf"), (DOCS_BUCKET, f"{EXAMPLE_DOCS_PREFIX}b.pdf")}


def test_second_run_creates_nothing_new_but_reapplies_role(docs):
    _, iam, s3, vec, agent, _ = run(docs)
    role = iam.roles[EXAMPLE_KB_ROLE]
    role["policies"]["kb"], role["trust"], role["tags"] = "{}", "{}", []  # deriva manual
    vec.created.clear(), agent.created.clear()
    n_roles = len(iam.roles)
    kb, *_ = run(docs, iam=iam, s3=s3, vec=vec, agent=agent)
    assert kb == "KB1"
    assert vec.created == [] and agent.created == [] and len(iam.roles) == n_roles
    assert json.loads(role["policies"]["kb"]) == example_kb_role_policy(ACC, REGION)
    assert json.loads(role["trust"]) == kb_role_trust(ACC)
    assert role["tags"] == [{"Key": PERMANENT_TAG[0], "Value": PERMANENT_TAG[1]}]
    assert len(agent.jobs) == 2  # reingesta, no duplica recursos


def test_second_run_finds_resources_on_later_pages(docs):
    vec = FakeVec(page_size=1)
    vec.add_bucket("alumno-vec", indexes={"idx": INDEX_OK})
    vec.add_bucket(EXAMPLE_VECTOR_BUCKET, indexes={"otro": INDEX_OK, "indice": INDEX_OK})
    agent = FakeAgent(page_size=1)
    agent.add_kb("KBA", name="kb-de-un-alumno", tags={})
    agent.add_kb("KBE")
    agent.add_source("DSX", name="otra", config={"type": "S3", "s3Configuration": {"bucketArn": "x"}})
    agent.add_source("DSE")
    kb, _, _, vec, agent, _ = run(docs, vec=vec, agent=agent)
    assert kb == "KBE" and vec.created == [] and agent.created == []
    assert agent.jobs == [("KBE", "DSE")]


# --- adopción: solo se reutiliza lo que es de verdad la KB de ejemplo ---

@pytest.mark.parametrize("kb", [
    {"role": f"arn:aws:iam::{ACC}:role/taller-bedrock-kb-taller-s1-alumno01"},
    {"tags": {}},
    {"tags": {"taller-sesion": "s1"}},
    {"storage": {"type": "S3_VECTORS", "s3VectorsConfiguration": {
        "indexArn": f"arn:aws:s3vectors:{REGION}:{ACC}:bucket/alumno-vec/index/indice"}}},
], ids=["otro-rol", "sin-etiquetas", "otra-etiqueta", "otro-indice"])
def test_kb_with_same_name_that_is_not_the_example_aborts(docs, kb):
    agent = FakeAgent()
    agent.add_kb("KBX", **kb)
    with pytest.raises(SystemExit, match=r"KB 'taller-ejemplo' \(KBX\) que no es la de ejemplo"):
        run(docs, vec=vec_listo(), agent=agent)
    assert agent.created == [] and agent.jobs == []


@pytest.mark.parametrize("status", ["DELETING", "UPDATING", "FAILED", "DELETE_UNSUCCESSFUL"])
def test_adopted_kb_in_bad_state_aborts_with_clear_error(docs, status):
    agent = FakeAgent()
    agent.add_kb("KBE", status=status)
    with pytest.raises(SystemExit, match=f"KBE.*{status}"):
        run(docs, vec=vec_listo(), agent=agent)
    assert agent.jobs == []


@pytest.mark.parametrize("s3conf", [
    {"bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}"},
    {"bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}", "inclusionPrefixes": ["alumno01/"]},
    {"bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}", "inclusionPrefixes": ["ejemplo/", "alumno01/"]},
    {"bucketArn": "arn:aws:s3:::otro-bucket", "inclusionPrefixes": ["ejemplo/"]},
], ids=["sin-prefijo", "otro-prefijo", "prefijo-de-mas", "otro-bucket"])
def test_data_source_with_other_config_aborts(docs, s3conf):
    agent = FakeAgent()
    agent.add_kb("KBE")
    agent.add_source("DSE", config={"type": "S3", "s3Configuration": s3conf})
    with pytest.raises(SystemExit, match="fuente de datos 'documentos'"):
        run(docs, vec=vec_listo(), agent=agent)
    assert agent.created == [] and agent.jobs == []


@pytest.mark.parametrize("index", [
    {"dimension": 1536},
    {"distanceMetric": "euclidean"},
    {"metadataConfiguration": {"nonFilterableMetadataKeys": ["AMAZON_BEDROCK_TEXT"]}},
    {"metadataConfiguration": {}},
], ids=["dimension", "metrica", "claves", "sin-claves"])
def test_index_with_other_config_aborts(docs, index):
    agent = FakeAgent()
    with pytest.raises(SystemExit, match="índice 'indice'"):
        run(docs, vec=vec_listo(**index), agent=agent)
    assert agent.created == [] and agent.jobs == []


def test_index_with_keys_in_other_order_is_accepted(docs):
    vec = vec_listo(metadataConfiguration={
        "nonFilterableMetadataKeys": ["AMAZON_BEDROCK_METADATA", "AMAZON_BEDROCK_TEXT"]})
    kb, *_ = run(docs, vec=vec)
    assert kb == "KB1" and vec.created == []


def test_missing_index_after_create_raises(docs):
    class VecSinIndice(FakeVec):
        def list_indexes(self, vectorBucketName, **kw):
            return {"indexes": []}

    with pytest.raises(RuntimeError, match="índice"):
        run(docs, vec=VecSinIndice())


# --- comprobaciones previas: nada se crea si faltan ---

def test_no_pdfs_aborts_before_creating_anything(tmp_path):
    (tmp_path / "notas.md").write_bytes(b"x")
    iam, s3, vec, agent = FakeIam(), docs_s3(), FakeVec(), FakeAgent()
    with pytest.raises(SystemExit, match="PDF"):
        run(tmp_path, iam=iam, s3=s3, vec=vec, agent=agent)
    assert nothing_created(iam, vec, agent) and not s3.objects


def test_missing_docs_bucket_aborts_before_creating_anything(docs):
    iam, s3, vec, agent = FakeIam(), FakeS3(), FakeVec(), FakeAgent()
    with pytest.raises(SystemExit, match="aula.alta"):
        run(docs, iam=iam, s3=s3, vec=vec, agent=agent)
    assert nothing_created(iam, vec, agent) and not s3.objects


def test_other_head_bucket_error_is_not_swallowed(docs):
    class S3Prohibido(FakeS3):
        def head_bucket(self, Bucket):
            raise aws_error("403", "Forbidden", "HeadBucket")

    with pytest.raises(ClientError):
        run(docs, s3=S3Prohibido())


# --- documentos ---

class PagedS3(FakeS3):
    """list_objects_v2 de una clave por página, como la API con ContinuationToken."""

    def list_objects_v2(self, Bucket, Prefix="", ContinuationToken=None, **kw):
        keys = sorted(k for b, k in self.objects if b == Bucket and k.startswith(Prefix))
        start = int(ContinuationToken or 0)
        resp = {"Contents": [{"Key": k} for k in keys[start:start + 1]],
                "IsTruncated": start + 1 < len(keys)}
        if resp["IsTruncated"]:
            resp["NextContinuationToken"] = str(start + 1)
        return resp


def test_removes_remote_docs_missing_locally_only_under_example_prefix(docs):
    s3 = PagedS3()
    s3.create_bucket(Bucket=DOCS_BUCKET)
    ajenos = {(DOCS_BUCKET, "alumno01/viejo.pdf"), (DOCS_BUCKET, "ejemplo-otro/viejo.pdf"),
              (DOCS_BUCKET, "viejo.pdf"), ("otro-bucket", "ejemplo/viejo.pdf")}
    s3.objects |= ajenos | {(DOCS_BUCKET, "ejemplo/viejo.pdf"), (DOCS_BUCKET, "ejemplo/viejo2.pdf"),
                            (DOCS_BUCKET, "ejemplo/a.pdf")}
    logs = []
    run(docs, s3=s3, logs=logs)
    assert s3.objects == ajenos | {(DOCS_BUCKET, "ejemplo/a.pdf"), (DOCS_BUCKET, "ejemplo/b.pdf")}
    assert sorted(k for _, k in s3.log) == ["ejemplo/viejo.pdf", "ejemplo/viejo2.pdf"]
    assert any("ejemplo/viejo.pdf" in m for m in logs)


# --- reintentos mientras se propaga el rol ---

def test_retries_while_role_propagates_and_logs_aws_message(docs):
    errors = [aws_error("ValidationException", ROLE_MSG)] * 2
    logs = []
    kb, *_, agent, sleeps = run(docs, agent=FakeAgent(create_errors=errors, kb_polls=0), logs=logs)
    assert kb == "KB1" and agent.create_kb_calls == 3
    assert sleeps == [POLL_SECONDS] * 2
    assert sum(ROLE_MSG in m for m in logs) == 2


def test_role_error_that_never_clears_is_raised_after_exact_retries(docs):
    agent = FakeAgent(create_errors=[aws_error("ValidationException", ROLE_MSG)] * 99)
    sleeps = []
    with pytest.raises(ClientError):
        run(docs, agent=agent, sleeps=sleeps)
    assert agent.create_kb_calls == ROLE_RETRIES
    assert sleeps == [POLL_SECONDS] * (ROLE_RETRIES - 1)


@pytest.mark.parametrize("error", [
    aws_error("ValidationException", "The embedding model ARN is not valid"),
    aws_error("AccessDeniedException", "not authorized to perform iam:PassRole on role x"),
    aws_error("ThrottlingException", "Rate exceeded"),
], ids=["validation-sin-rol", "access-denied", "throttling"])
def test_other_create_errors_are_not_retried(docs, error):
    agent = FakeAgent(create_errors=[error] * 99)
    sleeps = []
    with pytest.raises(ClientError) as exc:
        run(docs, agent=agent, sleeps=sleeps)
    assert exc.value is error
    assert agent.create_kb_calls == 1 and sleeps == []


# --- espera de la KB ---

def test_waits_until_new_kb_is_active(docs):
    *_, sleeps = run(docs, agent=FakeAgent(kb_polls=3))
    assert sleeps == [POLL_SECONDS] * 3


def test_new_kb_that_ends_failed_raises(docs):
    agent = FakeAgent(kb_final="FAILED")
    with pytest.raises(RuntimeError, match="KB1.*FAILED"):
        run(docs, agent=agent)
    assert agent.jobs == []


def test_new_kb_that_never_gets_active_times_out(docs):
    agent, sleeps = FakeAgent(kb_polls=10**6), []
    with pytest.raises(RuntimeError, match="KB1 no está ACTIVE"):
        run(docs, agent=agent, sleeps=sleeps)
    assert sleeps == [POLL_SECONDS] * MAX_POLLS and agent.jobs == []


# --- ingesta ---

def test_ingestion_failure_raises_with_reason(docs):
    with pytest.raises(RuntimeError, match="sin permisos"):
        run(docs, agent=FakeAgent(ingest_status="FAILED"))


@pytest.mark.parametrize("status", ["STOPPED", "STOPPING"])
def test_stopped_ingestion_raises(docs, status):
    with pytest.raises(RuntimeError, match=f"J1.*{status}"):
        run(docs, agent=FakeAgent(ingest_status=status))


def test_complete_ingestion_with_failed_documents_raises(docs):
    stats = {"numberOfDocumentsScanned": 3, "numberOfNewDocumentsIndexed": 1,
             "numberOfModifiedDocumentsIndexed": 0, "numberOfDocumentsFailed": 2}
    with pytest.raises(RuntimeError, match="2 documentos fallidos"):
        run(docs, agent=FakeAgent(stats=stats))


def test_ingestion_log_has_scanned_new_and_modified(docs):
    stats = {"numberOfDocumentsScanned": 7, "numberOfNewDocumentsIndexed": 4,
             "numberOfModifiedDocumentsIndexed": 2, "numberOfDocumentsFailed": 0}
    logs = []
    run(docs, agent=FakeAgent(stats=stats), logs=logs)
    assert any("7 escaneados" in m and "4 nuevos" in m and "2 modificados" in m for m in logs)


def test_ingestion_already_running_gives_spanish_message(docs):
    conflict = aws_error("ConflictException", "An ingestion job is already in progress", "StartIngestionJob")
    with pytest.raises(SystemExit, match="Ya hay una sincronización en marcha"):
        run(docs, agent=FakeAgent(start_error=conflict))


def test_other_start_ingestion_error_is_raised(docs):
    error = aws_error("AccessDeniedException", "no", "StartIngestionJob")
    with pytest.raises(ClientError):
        run(docs, agent=FakeAgent(start_error=error))


def test_ingestion_timeout_names_the_job(docs):
    sleeps = []
    with pytest.raises(RuntimeError, match="J1"):
        run(docs, agent=FakeAgent(ingest_status="IN_PROGRESS", kb_polls=0), sleeps=sleeps)
    assert sleeps == [POLL_SECONDS] * MAX_POLLS


# --- salida y CLI ---

def test_kb_id_appears_in_log(docs):
    logs = []
    run(docs, logs=logs)
    assert "KB1" in logs[-1]


def test_main_with_wrong_account_exits_without_touching_anything(monkeypatch):
    monkeypatch.setattr(ejemplo, "make_clients", lambda perfil: (None, None, None, None, FakeSts("111111111111")))

    def no_llamar(**kw):
        raise AssertionError("prepare_example no debe ejecutarse en otra cuenta")

    monkeypatch.setattr(ejemplo, "prepare_example", no_llamar)
    with pytest.raises(SystemExit, match="111111111111"):
        ejemplo.main([])


def test_main_with_right_account_runs_prepare(monkeypatch):
    clients = ("iam", "s3", "vec", "agent", FakeSts())
    monkeypatch.setattr(ejemplo, "make_clients", lambda perfil: clients)
    seen = {}
    monkeypatch.setattr(ejemplo, "prepare_example", lambda **kw: seen.update(kw))
    ejemplo.main(["--perfil", "x"])
    assert seen == {"iam": "iam", "s3": "s3", "s3vectors": "vec", "bedrock_agent": "agent", "account_id": ACC}
