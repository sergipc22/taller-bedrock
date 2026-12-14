"""Monta la KB de ejemplo permanente (plan B del taller). Idempotente: se puede repetir.

Uso (una vez, antes de la primera sesión): uv run python -m aula.ejemplo [--perfil taller-bedrock]
"""
import argparse
import json
import sys
import time
from pathlib import Path

from botocore.exceptions import ClientError

from aula.naming import (
    ACCOUNT_ID, DOCS_BUCKET, EXAMPLE_DOCS_PREFIX, EXAMPLE_KB_ROLE, EXAMPLE_VECTOR_BUCKET,
    PERMANENT_TAG, REGION,
)
from aula.policy import EMBED_MODEL, example_kb_role_policy, kb_role_trust

KB_NAME = "taller-ejemplo"
DS_NAME = "documentos"
INDEX_NAME = "indice"
DEFAULT_DOCS = Path(__file__).resolve().parent.parent / "materiales" / "documentos-ejemplo"
ROLE_RETRIES = 8  # el rol recién creado tarda en propagarse por IAM
POLL_SECONDS = 10
MAX_POLLS = 60


def _paged(call, key, **kw):
    while True:
        resp = call(**kw)
        yield from resp.get(key, [])
        if not resp.get("nextToken"):
            return
        kw["nextToken"] = resp["nextToken"]


def _ensure_role(iam, account_id: str, log) -> str:
    try:
        iam.get_role(RoleName=EXAMPLE_KB_ROLE)
    except ClientError as e:
        if e.response["Error"]["Code"] != "NoSuchEntity":
            raise
        iam.create_role(
            RoleName=EXAMPLE_KB_ROLE,
            AssumeRolePolicyDocument=json.dumps(kb_role_trust(account_id)),
            Tags=[{"Key": PERMANENT_TAG[0], "Value": PERMANENT_TAG[1]}],
        )
        log(f"Rol {EXAMPLE_KB_ROLE} creado")
    # Siempre: así un cambio de política se aplica al repetir el comando
    iam.put_role_policy(
        RoleName=EXAMPLE_KB_ROLE, PolicyName="kb",
        PolicyDocument=json.dumps(example_kb_role_policy(account_id, REGION)),
    )
    return f"arn:aws:iam::{account_id}:role/{EXAMPLE_KB_ROLE}"


def _ensure_vectors(s3vectors, log) -> str:
    names = {b["vectorBucketName"] for b in _paged(s3vectors.list_vector_buckets, "vectorBuckets")}
    if EXAMPLE_VECTOR_BUCKET not in names:
        s3vectors.create_vector_bucket(
            vectorBucketName=EXAMPLE_VECTOR_BUCKET, tags={PERMANENT_TAG[0]: PERMANENT_TAG[1]})
        log(f"Vector bucket {EXAMPLE_VECTOR_BUCKET} creado")

    def find():
        idx = _paged(s3vectors.list_indexes, "indexes", vectorBucketName=EXAMPLE_VECTOR_BUCKET)
        return next((i["indexArn"] for i in idx if i["indexName"] == INDEX_NAME), None)

    arn = find()
    if arn is None:
        s3vectors.create_index(
            vectorBucketName=EXAMPLE_VECTOR_BUCKET, indexName=INDEX_NAME,
            dataType="float32", dimension=1024, distanceMetric="cosine",
            # Valores que funcionaron en el ensayo: el texto y los metadatos de Bedrock
            # no pueden ser filtrables o el índice rechaza los chunks grandes.
            metadataConfiguration={
                "nonFilterableMetadataKeys": ["AMAZON_BEDROCK_TEXT", "AMAZON_BEDROCK_METADATA"]},
        )
        log(f"Índice {INDEX_NAME} creado")
        arn = find()
    if arn is None:
        raise RuntimeError(f"No se encuentra el índice {INDEX_NAME} en {EXAMPLE_VECTOR_BUCKET} tras crearlo")
    return arn


def _upload_docs(s3, docs_dir: Path, log):
    pdfs = sorted(p for p in Path(docs_dir).glob("*.pdf") if p.is_file())
    for p in pdfs:
        s3.put_object(Bucket=DOCS_BUCKET, Key=f"{EXAMPLE_DOCS_PREFIX}{p.name}", Body=p.read_bytes())
    log(f"{len(pdfs)} PDF subidos a s3://{DOCS_BUCKET}/{EXAMPLE_DOCS_PREFIX}")


def _wait_kb_active(agent, kb_id: str, sleep):
    for _ in range(MAX_POLLS):
        status = agent.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]["status"]
        if status == "ACTIVE":
            return
        if status in ("FAILED", "DELETE_UNSUCCESSFUL"):
            raise RuntimeError(f"La KB {kb_id} ha quedado en estado {status}")
        sleep(POLL_SECONDS)
    raise RuntimeError(f"La KB {kb_id} no está ACTIVE tras esperar {MAX_POLLS * POLL_SECONDS} s")


def _ensure_kb(agent, role_arn: str, index_arn: str, sleep, log) -> str:
    for s in _paged(agent.list_knowledge_bases, "knowledgeBaseSummaries"):
        if s.get("name") == KB_NAME:
            kb_id = s["knowledgeBaseId"]
            break
    else:
        resp = None
        for attempt in range(ROLE_RETRIES):
            try:
                resp = agent.create_knowledge_base(
                    name=KB_NAME, roleArn=role_arn,
                    knowledgeBaseConfiguration={
                        "type": "VECTOR",
                        "vectorKnowledgeBaseConfiguration": {
                            "embeddingModelArn": f"arn:aws:bedrock:{REGION}::foundation-model/{EMBED_MODEL}"},
                    },
                    storageConfiguration={
                        "type": "S3_VECTORS", "s3VectorsConfiguration": {"indexArn": index_arn}},
                    tags={PERMANENT_TAG[0]: PERMANENT_TAG[1]},
                )
                break
            except ClientError as e:
                if e.response["Error"]["Code"] != "ValidationException" or attempt == ROLE_RETRIES - 1:
                    raise
                log("El rol aún no se ha propagado; reintento")
                sleep(POLL_SECONDS)
        if resp is None:  # inalcanzable: el último intento relanza el error
            raise RuntimeError("No se pudo crear la KB")
        kb_id = resp["knowledgeBase"]["knowledgeBaseId"]
        log(f"KB {KB_NAME} creada ({kb_id})")
    _wait_kb_active(agent, kb_id, sleep)
    return kb_id


def _ensure_data_source(agent, kb_id: str, log) -> str:
    for d in _paged(agent.list_data_sources, "dataSourceSummaries", knowledgeBaseId=kb_id):
        if d.get("name") == DS_NAME:
            return d["dataSourceId"]
    resp = agent.create_data_source(
        knowledgeBaseId=kb_id, name=DS_NAME,
        dataSourceConfiguration={
            "type": "S3",
            # El prefijo es obligatorio: el rol de la KB de ejemplo solo puede listar
            # ese prefijo, y sin él la sincronización falla al enumerar el bucket.
            "s3Configuration": {
                "bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}", "inclusionPrefixes": [EXAMPLE_DOCS_PREFIX]},
        },
    )
    log(f"Fuente de datos {DS_NAME} creada")
    return resp["dataSource"]["dataSourceId"]


def _ingest(agent, kb_id: str, ds_id: str, sleep, log):
    job = agent.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]
    for _ in range(MAX_POLLS):
        job = agent.get_ingestion_job(
            knowledgeBaseId=kb_id, dataSourceId=ds_id,
            ingestionJobId=job["ingestionJobId"])["ingestionJob"]
        if job["status"] == "COMPLETE":
            st = job.get("statistics", {})
            log(f"Sincronizada: {st.get('numberOfNewDocumentsIndexed', 0)} documentos nuevos, "
                f"{st.get('numberOfDocumentsFailed', 0)} fallidos")
            return
        if job["status"] == "FAILED":
            raise RuntimeError(f"La sincronización ha fallado: {'; '.join(job.get('failureReasons', []))}")
        sleep(POLL_SECONDS)
    raise RuntimeError("La sincronización no ha terminado a tiempo")


def prepare_example(*, iam, s3, s3vectors, bedrock_agent, account_id: str,
                    docs_dir: Path = DEFAULT_DOCS, log=print, sleep=time.sleep) -> str:
    """Crea lo que falte de la KB de ejemplo y devuelve su ID."""
    role_arn = _ensure_role(iam, account_id, log)
    index_arn = _ensure_vectors(s3vectors, log)
    _upload_docs(s3, docs_dir, log)
    kb_id = _ensure_kb(bedrock_agent, role_arn, index_arn, sleep, log)
    ds_id = _ensure_data_source(bedrock_agent, kb_id, log)
    _ingest(bedrock_agent, kb_id, ds_id, sleep, log)
    log(f"KB de ejemplo lista: {kb_id}. Pon este ID en el guion / config.yaml del plan B")
    return kb_id


def make_clients(profile: str):
    import boto3

    sess = boto3.Session(profile_name=profile, region_name=REGION)
    return (sess.client("iam"), sess.client("s3"), sess.client("s3vectors"),
            sess.client("bedrock-agent"), sess.client("sts"))


def main(argv=None):
    p = argparse.ArgumentParser(description="Monta la KB de ejemplo permanente del taller")
    p.add_argument("--perfil", default="taller-bedrock")
    args = p.parse_args(argv)
    iam, s3, s3vectors, agent, sts = make_clients(args.perfil)
    account = sts.get_caller_identity()["Account"]
    if account != ACCOUNT_ID:
        sys.exit(f"Cuenta {account} no es la del taller ({ACCOUNT_ID}). Abortado.")
    prepare_example(iam=iam, s3=s3, s3vectors=s3vectors, bedrock_agent=agent, account_id=account)


if __name__ == "__main__":
    main()
