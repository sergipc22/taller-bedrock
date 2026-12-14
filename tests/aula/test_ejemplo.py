import json

import pytest
from botocore.exceptions import ClientError

from aula.ejemplo import prepare_example
from aula.naming import (
    DOCS_BUCKET, EXAMPLE_DOCS_PREFIX, EXAMPLE_KB_ROLE, EXAMPLE_VECTOR_BUCKET, PERMANENT_TAG, REGION,
)
from aula.policy import EMBED_MODEL, example_kb_role_policy, kb_role_trust
from fakes import FakeIam, FakeS3, _err

ACC = "452654868747"
TAG_DICT = {PERMANENT_TAG[0]: PERMANENT_TAG[1]}


class FakeVec:
    def __init__(self):
        self.buckets, self.created = {}, []

    def list_vector_buckets(self, **kw):
        return {"vectorBuckets": [
            {"vectorBucketName": n, "vectorBucketArn": b["arn"]} for n, b in self.buckets.items()]}

    def create_vector_bucket(self, vectorBucketName, tags=None):
        self.created.append(("bucket", vectorBucketName))
        arn = f"arn:aws:s3vectors:{REGION}:{ACC}:bucket/{vectorBucketName}"
        self.buckets[vectorBucketName] = {"arn": arn, "tags": tags, "indexes": {}}

    def list_indexes(self, vectorBucketName, **kw):
        b = self.buckets[vectorBucketName]
        return {"indexes": [{"indexName": i, "indexArn": v["arn"]} for i, v in b["indexes"].items()]}

    def create_index(self, vectorBucketName, indexName, **kw):
        self.created.append(("index", indexName))
        b = self.buckets[vectorBucketName]
        b["indexes"][indexName] = {"arn": f"{b['arn']}/index/{indexName}", **kw}


class FakeAgent:
    def __init__(self, role_failures=0, ingest_status="COMPLETE", kb_polls=1):
        self.kbs, self.sources, self.jobs = {}, {}, []
        self.role_failures, self.ingest_status, self.kb_polls = role_failures, ingest_status, kb_polls
        self.created = []
        self.create_kb_calls = 0

    def list_knowledge_bases(self, **kw):
        return {"knowledgeBaseSummaries": [{"knowledgeBaseId": k, "name": v["name"]} for k, v in self.kbs.items()]}

    def create_knowledge_base(self, **kw):
        self.create_kb_calls += 1
        if self.role_failures:
            self.role_failures -= 1
            raise _err("ValidationException", "CreateKnowledgeBase")
        self.created.append("kb")
        self.kbs["KB1"] = {**kw, "polls": self.kb_polls}
        return {"knowledgeBase": {"knowledgeBaseId": "KB1", "status": "CREATING"}}

    def get_knowledge_base(self, knowledgeBaseId):
        kb = self.kbs[knowledgeBaseId]
        kb["polls"] -= 1
        return {"knowledgeBase": {"status": "ACTIVE" if kb["polls"] < 0 else "CREATING"}}

    def list_data_sources(self, knowledgeBaseId, **kw):
        return {"dataSourceSummaries": [
            {"dataSourceId": d, "name": v["name"]} for d, v in self.sources.items()]}

    def create_data_source(self, **kw):
        self.created.append("ds")
        self.sources["DS1"] = kw
        return {"dataSource": {"dataSourceId": "DS1"}}

    def start_ingestion_job(self, knowledgeBaseId, dataSourceId):
        self.jobs.append((knowledgeBaseId, dataSourceId))
        return {"ingestionJob": {"ingestionJobId": "J1", "status": "STARTING"}}

    def get_ingestion_job(self, knowledgeBaseId, dataSourceId, ingestionJobId):
        job = {"status": self.ingest_status,
               "statistics": {"numberOfNewDocumentsIndexed": 3, "numberOfDocumentsFailed": 0}}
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


def run(docs, iam=None, s3=None, vec=None, agent=None, **kw):
    iam, s3, vec, agent = iam or FakeIam(), s3 or FakeS3(), vec or FakeVec(), agent or FakeAgent()
    sleeps = []
    kb = prepare_example(iam=iam, s3=s3, s3vectors=vec, bedrock_agent=agent, account_id=ACC,
                         docs_dir=docs, log=lambda *a: None, sleep=sleeps.append, **kw)
    return kb, iam, s3, vec, agent, sleeps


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
    assert (idx["dataType"], idx["dimension"], idx["distanceMetric"]) == ("float32", 1024, "cosine")
    assert idx["metadataConfiguration"] == {
        "nonFilterableMetadataKeys": ["AMAZON_BEDROCK_TEXT", "AMAZON_BEDROCK_METADATA"]}
    k = agent.kbs["KB1"]
    assert k["name"] == "taller-ejemplo" and k["tags"] == TAG_DICT
    assert k["roleArn"] == f"arn:aws:iam::{ACC}:role/{EXAMPLE_KB_ROLE}"
    assert k["knowledgeBaseConfiguration"] == {
        "type": "VECTOR",
        "vectorKnowledgeBaseConfiguration": {
            "embeddingModelArn": f"arn:aws:bedrock:{REGION}::foundation-model/{EMBED_MODEL}"}}
    assert k["storageConfiguration"] == {
        "type": "S3_VECTORS", "s3VectorsConfiguration": {"indexArn": idx["arn"]}}
    ds = agent.sources["DS1"]
    assert ds["name"] == "documentos"
    assert ds["dataSourceConfiguration"] == {
        "type": "S3", "s3Configuration": {
            "bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}", "inclusionPrefixes": [EXAMPLE_DOCS_PREFIX]}}
    assert agent.jobs == [("KB1", "DS1")]


def test_uploads_only_pdfs_under_example_prefix(docs):
    _, _, s3, *_ = run(docs)
    assert s3.objects == {(DOCS_BUCKET, f"{EXAMPLE_DOCS_PREFIX}a.pdf"), (DOCS_BUCKET, f"{EXAMPLE_DOCS_PREFIX}b.pdf")}


def test_second_run_creates_nothing_new_but_reputs_role_policy(docs):
    _, iam, s3, vec, agent, _ = run(docs)
    iam.roles[EXAMPLE_KB_ROLE]["policies"]["kb"] = "{}"  # deriva manual
    vec.created.clear(), agent.created.clear()
    n_roles = len(iam.roles)
    kb, *_ = run(docs, iam=iam, s3=s3, vec=vec, agent=agent)
    assert kb == "KB1"
    assert vec.created == [] and agent.created == [] and len(iam.roles) == n_roles
    assert json.loads(iam.roles[EXAMPLE_KB_ROLE]["policies"]["kb"]) == example_kb_role_policy(ACC, REGION)
    assert len(agent.jobs) == 2  # reingesta, no duplica recursos


def test_retries_while_role_propagates(docs):
    kb, *_, agent, sleeps = run(docs, agent=FakeAgent(role_failures=2))
    assert kb == "KB1" and agent.create_kb_calls == 3 and len(sleeps) >= 2


def test_role_error_that_never_clears_is_raised(docs):
    with pytest.raises(ClientError):
        run(docs, agent=FakeAgent(role_failures=99))


def test_ingestion_failure_raises_with_reason(docs):
    with pytest.raises(RuntimeError, match="sin permisos"):
        run(docs, agent=FakeAgent(ingest_status="FAILED"))


def test_missing_index_after_create_raises(docs):
    class VecSinIndice(FakeVec):
        def list_indexes(self, vectorBucketName, **kw):
            return {"indexes": []}

    with pytest.raises(RuntimeError, match="índice"):
        run(docs, vec=VecSinIndice())
