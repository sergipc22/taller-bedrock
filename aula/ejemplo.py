"""Monta la KB de ejemplo permanente (plan B del taller). Idempotente: se puede repetir.

Uso (una vez, antes de la primera sesión): uv run python -m aula.ejemplo [--perfil taller-bedrock]
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

from botocore.exceptions import ClientError

from aula.baja import _token_pages
from aula.naming import (
    ACCOUNT_ID, DOCS_BUCKET, EXAMPLE_DOCS_PREFIX, EXAMPLE_KB_ROLE, EXAMPLE_VECTOR_BUCKET,
    PERMANENT_TAG, REGION,
)
from aula.policy import EMBED_MODEL, example_kb_role_policy, kb_role_trust

KB_NAME = "taller-ejemplo"
DS_NAME = "documentos"
INDEX_NAME = "indice"
INDEX_DATA_TYPE, INDEX_DIMENSION, INDEX_METRIC = "float32", 1024, "cosine"
INDEX_NON_FILTERABLE = ("AMAZON_BEDROCK_TEXT", "AMAZON_BEDROCK_METADATA")
DEFAULT_DOCS = Path(__file__).resolve().parent.parent / "materiales" / "documentos-ejemplo"
ROLE_RETRIES = 8  # el rol recién creado tarda en propagarse por IAM
POLL_SECONDS = 10
MAX_POLLS = 60
# Así describe Bedrock (ValidationException) que todavía no puede asumir el rol
_ROLE_ERROR_RE = re.compile(r"role|assume|permission", re.IGNORECASE)


def _paged(call, key, **kw):
    while True:
        resp = call(**kw)
        yield from resp.get(key, [])
        if not resp.get("nextToken"):
            return
        kw["nextToken"] = resp["nextToken"]


def _local_pdfs(docs_dir: Path) -> list[Path]:
    return sorted(p for p in Path(docs_dir).glob("*.pdf") if p.is_file())


def _check_docs_bucket(s3):
    try:
        s3.head_bucket(Bucket=DOCS_BUCKET)
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("404", "NoSuchBucket", "NotFound"):
            raise
        sys.exit(f"No existe el bucket de documentos {DOCS_BUCKET}: ejecuta antes aula.alta. Abortado.")


def _ensure_role(iam, account_id: str, log) -> str:
    trust = json.dumps(kb_role_trust(account_id))
    tags = [{"Key": PERMANENT_TAG[0], "Value": PERMANENT_TAG[1]}]
    try:
        iam.get_role(RoleName=EXAMPLE_KB_ROLE)
    except ClientError as e:
        if e.response["Error"]["Code"] != "NoSuchEntity":
            raise
        iam.create_role(RoleName=EXAMPLE_KB_ROLE, AssumeRolePolicyDocument=trust, Tags=tags)
        log(f"Rol {EXAMPLE_KB_ROLE} creado")
    else:
        # El rol ya existía: se corrige cualquier deriva de la confianza y las etiquetas
        iam.update_assume_role_policy(RoleName=EXAMPLE_KB_ROLE, PolicyDocument=trust)
        iam.tag_role(RoleName=EXAMPLE_KB_ROLE, Tags=tags)
    # Siempre: así un cambio de política se aplica al repetir el comando
    iam.put_role_policy(
        RoleName=EXAMPLE_KB_ROLE, PolicyName="kb",
        PolicyDocument=json.dumps(example_kb_role_policy(account_id, REGION)),
    )
    return f"arn:aws:iam::{account_id}:role/{EXAMPLE_KB_ROLE}"


def _check_index(s3vectors):
    """Aborta si el índice que ya existe no tiene la configuración de la KB de ejemplo."""
    idx = s3vectors.get_index(vectorBucketName=EXAMPLE_VECTOR_BUCKET, indexName=INDEX_NAME)["index"]
    keys = idx.get("metadataConfiguration", {}).get("nonFilterableMetadataKeys", [])
    found = (idx.get("dataType"), idx.get("dimension"), idx.get("distanceMetric"), sorted(keys))
    wanted = (INDEX_DATA_TYPE, INDEX_DIMENSION, INDEX_METRIC, sorted(INDEX_NON_FILTERABLE))
    if found != wanted:
        sys.exit(
            f"El índice '{INDEX_NAME}' de {EXAMPLE_VECTOR_BUCKET} no es el de ejemplo "
            f"(tipo/dimensión/métrica/claves no filtrables: {found}; se esperaba {wanted}); "
            "bórralo y repite. Abortado.")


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
            dataType=INDEX_DATA_TYPE, dimension=INDEX_DIMENSION, distanceMetric=INDEX_METRIC,
            # Valores que funcionaron en el ensayo: el texto y los metadatos de Bedrock
            # no pueden ser filtrables o el índice rechaza los chunks grandes.
            metadataConfiguration={"nonFilterableMetadataKeys": list(INDEX_NON_FILTERABLE)},
        )
        log(f"Índice {INDEX_NAME} creado")
        arn = find()
    if arn is None:
        raise RuntimeError(f"No se encuentra el índice {INDEX_NAME} en {EXAMPLE_VECTOR_BUCKET} tras crearlo")
    _check_index(s3vectors)
    return arn


def _sync_docs(s3, pdfs: list[Path], log):
    """Deja s3://DOCS_BUCKET/ejemplo/ igual que la carpeta local: sube los PDF y borra los que sobran."""
    keys = {f"{EXAMPLE_DOCS_PREFIX}{p.name}": p for p in pdfs}
    for key, p in keys.items():
        s3.put_object(Bucket=DOCS_BUCKET, Key=key, Body=p.read_bytes())
    log(f"{len(keys)} PDF subidos a s3://{DOCS_BUCKET}/{EXAMPLE_DOCS_PREFIX}")
    remote = [o["Key"] for o in _token_pages(
        s3.list_objects_v2, "Contents", "ContinuationToken", "NextContinuationToken",
        Bucket=DOCS_BUCKET, Prefix=EXAMPLE_DOCS_PREFIX)]
    for key in remote:
        # Solo el prefijo de ejemplo: el resto del bucket son las carpetas de los alumnos
        if key.startswith(EXAMPLE_DOCS_PREFIX) and key not in keys:
            s3.delete_object(Bucket=DOCS_BUCKET, Key=key)
            log(f"Borrado s3://{DOCS_BUCKET}/{key} (ya no está en la carpeta local)")


def _wait_kb_active(agent, kb_id: str, sleep):
    for _ in range(MAX_POLLS):
        status = agent.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]["status"]
        if status == "ACTIVE":
            return
        if status != "CREATING":
            raise RuntimeError(f"La KB {kb_id} ha quedado en estado {status}")
        sleep(POLL_SECONDS)
    raise RuntimeError(f"La KB {kb_id} no está ACTIVE tras esperar {MAX_POLLS * POLL_SECONDS} s")


def _check_adopted_kb(agent, kb_id: str, role_arn: str, index_arn: str):
    """Aborta si la KB que ya se llama como la de ejemplo no es la de ejemplo.

    baja borra toda KB sin la etiqueta permanente: adoptar una ajena sería dar por buena
    una KB que la siguiente baja va a borrar."""
    kb = agent.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]
    # Sin etiquetas, la API puede omitir el campo
    tags = agent.list_tags_for_resource(resourceArn=kb["knowledgeBaseArn"]).get("tags") or {}
    found_index = kb.get("storageConfiguration", {}).get("s3VectorsConfiguration", {}).get("indexArn")
    if (kb.get("roleArn") != role_arn or found_index != index_arn
            or tags.get(PERMANENT_TAG[0]) != PERMANENT_TAG[1]):
        sys.exit(
            f"Existe una KB '{KB_NAME}' ({kb_id}) que no es la de ejemplo "
            "(rol/índice/etiqueta distintos); bórrala o renómbrala. Abortado.")
    if kb["status"] not in ("ACTIVE", "CREATING"):
        sys.exit(
            f"La KB de ejemplo {kb_id} está en estado {kb['status']}: "
            "espera a que termine o bórrala desde la consola, y repite. Abortado.")


def _create_kb(agent, role_arn: str, index_arn: str, sleep, log) -> str:
    for attempt in range(1, ROLE_RETRIES + 1):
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
            return resp["knowledgeBase"]["knowledgeBaseId"]
        except ClientError as e:
            err = e.response["Error"]
            # Solo se reintenta el error del rol sin propagar; cualquier otro es definitivo
            role_pending = (err.get("Code") == "ValidationException"
                            and _ROLE_ERROR_RE.search(err.get("Message", "")))
            if not role_pending or attempt == ROLE_RETRIES:
                raise
            log(f"El rol aún no se ha propagado (intento {attempt} de {ROLE_RETRIES}): "
                f"{err.get('Message', '')}; reintento")
            sleep(POLL_SECONDS)
    raise RuntimeError("No se pudo crear la KB")  # inalcanzable: el último intento relanza el error


def _ensure_kb(agent, role_arn: str, index_arn: str, sleep, log) -> str:
    for s in _paged(agent.list_knowledge_bases, "knowledgeBaseSummaries"):
        if s.get("name") == KB_NAME:
            kb_id = s["knowledgeBaseId"]
            _check_adopted_kb(agent, kb_id, role_arn, index_arn)
            break
    else:
        kb_id = _create_kb(agent, role_arn, index_arn, sleep, log)
        log(f"KB {KB_NAME} creada ({kb_id})")
    _wait_kb_active(agent, kb_id, sleep)
    return kb_id


def _data_source_config() -> dict:
    return {
        "type": "S3",
        # El prefijo es obligatorio: el rol de la KB de ejemplo solo puede listar
        # ese prefijo, y sin él la sincronización falla al enumerar el bucket.
        "s3Configuration": {
            "bucketArn": f"arn:aws:s3:::{DOCS_BUCKET}", "inclusionPrefixes": [EXAMPLE_DOCS_PREFIX]},
    }


def _ensure_data_source(agent, kb_id: str, log) -> str:
    wanted = _data_source_config()
    for d in _paged(agent.list_data_sources, "dataSourceSummaries", knowledgeBaseId=kb_id):
        if d.get("name") != DS_NAME:
            continue
        ds_id = d["dataSourceId"]
        conf = agent.get_data_source(
            knowledgeBaseId=kb_id, dataSourceId=ds_id)["dataSource"].get("dataSourceConfiguration", {})
        s3conf = conf.get("s3Configuration", {})
        if (conf.get("type") != wanted["type"]
                or s3conf.get("bucketArn") != wanted["s3Configuration"]["bucketArn"]
                or s3conf.get("inclusionPrefixes") != wanted["s3Configuration"]["inclusionPrefixes"]):
            sys.exit(
                f"La fuente de datos '{DS_NAME}' ({ds_id}) de la KB {kb_id} no apunta solo a "
                f"s3://{DOCS_BUCKET}/{EXAMPLE_DOCS_PREFIX}; bórrala y repite. Abortado.")
        return ds_id
    resp = agent.create_data_source(knowledgeBaseId=kb_id, name=DS_NAME, dataSourceConfiguration=wanted)
    log(f"Fuente de datos {DS_NAME} creada")
    return resp["dataSource"]["dataSourceId"]


def _ingest(agent, kb_id: str, ds_id: str, sleep, log):
    try:
        job = agent.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConflictException":
            raise
        sys.exit(f"Ya hay una sincronización en marcha en la KB {kb_id}: "
                 "espera a que termine y repite. Abortado.")
    job_id = job["ingestionJobId"]
    for _ in range(MAX_POLLS):
        job = agent.get_ingestion_job(
            knowledgeBaseId=kb_id, dataSourceId=ds_id, ingestionJobId=job_id)["ingestionJob"]
        status = job["status"]
        if status == "COMPLETE":
            st = job.get("statistics", {})
            failed = st.get("numberOfDocumentsFailed", 0)
            summary = (f"{st.get('numberOfDocumentsScanned', 0)} escaneados, "
                       f"{st.get('numberOfNewDocumentsIndexed', 0)} nuevos, "
                       f"{st.get('numberOfModifiedDocumentsIndexed', 0)} modificados")
            if failed:
                reasons = "; ".join(job.get("failureReasons", []))
                raise RuntimeError(
                    f"La sincronización {job_id} ha terminado con {failed} documentos fallidos "
                    f"({summary}){': ' + reasons if reasons else ''}")
            log(f"Sincronizada: {summary}, 0 fallidos")
            return
        if status in ("FAILED", "STOPPING", "STOPPED"):
            raise RuntimeError(
                f"La sincronización {job_id} ha acabado en estado {status}: "
                f"{'; '.join(job.get('failureReasons', []))}")
        sleep(POLL_SECONDS)
    raise RuntimeError(
        f"La sincronización {job_id} no ha terminado tras esperar {MAX_POLLS * POLL_SECONDS} s")


def prepare_example(*, iam, s3, s3vectors, bedrock_agent, account_id: str,
                    docs_dir: Path = DEFAULT_DOCS, log=print, sleep=time.sleep) -> str:
    """Crea lo que falte de la KB de ejemplo y devuelve su ID."""
    # Comprobaciones previas: si fallan, no se ha creado nada
    pdfs = _local_pdfs(docs_dir)
    if not pdfs:
        sys.exit(f"No hay ningún PDF en {docs_dir}. Abortado.")
    _check_docs_bucket(s3)

    role_arn = _ensure_role(iam, account_id, log)
    index_arn = _ensure_vectors(s3vectors, log)
    _sync_docs(s3, pdfs, log)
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
