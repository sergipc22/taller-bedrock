"""Baja del aula: borra todo lo que crearon los alumnos de una sesión.

Uso: uv run python -m aula.baja --sesion <id> [--perfil taller-bedrock]

Nunca toca lo etiquetado como permanente, el bucket de documentos ni otra sesión.
"""
import argparse
import sys
import time
from dataclasses import dataclass, field
from typing import Any

from botocore.exceptions import ClientError

from aula.naming import (
    ACCOUNT_ID, DOCS_BUCKET, PERMANENT_TAG, REGION, SESSION_MSG, SESSION_TAG_KEY,
    group_name, kb_role_name, user_name, valid_session,
)

WAIT_INTERVAL = 5  # segundos entre consultas mientras se borra una KB
WAIT_TIMEOUT = 600  # tras esto, la KB se da por fallo (no se cuelga)
CONFIRM_WORD = "BORRAR"
_GONE = ("NoSuchEntity", "ResourceNotFoundException", "NotFoundException", "404", "NoSuchKey")


@dataclass
class Clients:
    iam: Any
    s3: Any
    bedrock_agent: Any
    s3vectors: Any
    sts: Any


@dataclass
class KbItem:
    id: str
    name: str
    data_sources: list[tuple[str, str]] = field(default_factory=list)  # (id, nombre)


@dataclass
class UserItem:
    name: str
    access_keys: int = 0
    login_profile: bool = False


@dataclass
class RoleItem:
    name: str
    policies: list[str] = field(default_factory=list)


@dataclass
class CleanupPlan:
    session: str
    kbs: list[KbItem] = field(default_factory=list)
    indexes: list[tuple[str, str]] = field(default_factory=list)  # (bucket, índice)
    vector_buckets: list[str] = field(default_factory=list)
    objects: list[str] = field(default_factory=list)
    users: list[UserItem] = field(default_factory=list)
    roles: list[RoleItem] = field(default_factory=list)
    group: str | None = None
    group_policies: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def has_work(self) -> bool:
        return bool(self.kbs or self.indexes or self.vector_buckets or self.objects
                    or self.users or self.roles or self.group)


@dataclass
class CleanupReport:
    deleted: list[str] = field(default_factory=list)
    failures: list[tuple[str, str]] = field(default_factory=list)


def _code(e: ClientError) -> str:
    return e.response["Error"]["Code"]


def _gone(e: Exception) -> bool:
    return isinstance(e, ClientError) and _code(e) in _GONE


def _iam_pages(call, key, **kw):
    """Recorre las páginas de IAM (Marker/IsTruncated)."""
    while True:
        resp = call(**kw)
        yield from resp.get(key, [])
        if not resp.get("IsTruncated"):
            return
        kw["Marker"] = resp["Marker"]


def _token_pages(call, key, token_in, token_out, **kw):
    while True:
        resp = call(**kw)
        yield from resp.get(key, [])
        if not resp.get(token_out):
            return
        kw[token_in] = resp[token_out]


def _is_permanent(tags: dict) -> bool:
    return tags.get(PERMANENT_TAG[0]) == PERMANENT_TAG[1]


def _arns_in(obj) -> set[str]:
    """Todos los ARN de S3 Vectors que aparecen en una configuración de almacenamiento."""
    if isinstance(obj, str):
        return {obj} if obj.startswith("arn:") and ":s3vectors:" in obj else set()
    found: set[str] = set()
    if isinstance(obj, dict):
        for v in obj.values():
            found |= _arns_in(v)
    elif isinstance(obj, list):
        for v in obj:
            found |= _arns_in(v)
    return found


def _plan_kbs(plan, bedrock_agent):
    """Devuelve los ARN de S3 Vectors que usa la KB permanente."""
    protected: set[str] = set()
    summaries = list(_token_pages(
        bedrock_agent.list_knowledge_bases, "knowledgeBaseSummaries", "nextToken", "nextToken"))
    for s in summaries:
        kb = bedrock_agent.get_knowledge_base(knowledgeBaseId=s["knowledgeBaseId"])["knowledgeBase"]
        try:
            tags = bedrock_agent.list_tags_for_resource(resourceArn=kb["knowledgeBaseArn"])["tags"]
        except Exception as e:
            # Sin poder leer las etiquetas no se sabe si es permanente: no se toca
            plan.warnings.append(f"KB {s['knowledgeBaseId']}: no se pudieron leer sus etiquetas ({e}); se omite")
            protected |= _arns_in(kb.get("storageConfiguration", {}))
            continue
        if _is_permanent(tags):
            protected |= _arns_in(kb.get("storageConfiguration", {}))
            continue
        item = KbItem(s["knowledgeBaseId"], s.get("name", ""))
        for ds in _token_pages(
            bedrock_agent.list_data_sources, "dataSourceSummaries", "nextToken", "nextToken",
            knowledgeBaseId=item.id,
        ):
            item.data_sources.append((ds["dataSourceId"], ds.get("name", "")))
        plan.kbs.append(item)
    return protected


def _plan_vectors(plan, s3vectors, protected: set[str]):
    buckets = _token_pages(s3vectors.list_vector_buckets, "vectorBuckets", "nextToken", "nextToken")
    for b in buckets:
        name, arn = b["vectorBucketName"], b["vectorBucketArn"]
        if arn in protected:
            continue
        try:
            tags = s3vectors.list_tags_for_resource(resourceArn=arn)["tags"]
        except Exception as e:
            plan.warnings.append(f"Vector bucket {name}: no se pudieron leer sus etiquetas ({e}); se omite")
            continue
        if _is_permanent(tags):
            continue
        idx = _token_pages(s3vectors.list_indexes, "indexes", "nextToken", "nextToken",
                           vectorBucketName=name)
        for i in idx:
            if i["indexArn"] not in protected:
                plan.indexes.append((name, i["indexName"]))
        plan.vector_buckets.append(name)


def _has_session_tag(tags, session: str) -> bool:
    return any(t["Key"] == SESSION_TAG_KEY and t["Value"] == session for t in tags)


def _plan_iam(plan, session, iam, s3):
    prefix = f"taller-{session}-alumno"
    group = group_name(session)
    names: set[str] = set()
    try:
        members = _iam_pages(iam.get_group, "Users", GroupName=group)
        names |= {u["UserName"] for u in members}
        plan.group = group
        plan.group_policies = list(_iam_pages(iam.list_group_policies, "PolicyNames", GroupName=group))
    except ClientError as e:
        if not _gone(e):
            raise
    # Usuarios de la sesión que se quedaron fuera del grupo (alta a medias): por nombre y etiqueta
    for u in _iam_pages(iam.list_users, "Users"):
        n = u["UserName"]
        if n.startswith(prefix) and _has_session_tag(iam.get_user(UserName=n)["User"].get("Tags", []), session):
            names.add(n)
    # Solo los usuarios de la sesión: el grupo podría tener miembros ajenos
    names = {n for n in names if n.startswith(prefix)}
    for n in sorted(names):
        keys = list(_iam_pages(iam.list_access_keys, "AccessKeyMetadata", UserName=n))
        try:
            iam.get_login_profile(UserName=n)
            profile = True
        except ClientError as e:
            if not _gone(e):
                raise
            profile = False
        plan.users.append(UserItem(n, len(keys), profile))
        plan.objects += [
            o["Key"] for o in _token_pages(
                s3.list_objects_v2, "Contents", "ContinuationToken", "NextContinuationToken",
                Bucket=DOCS_BUCKET, Prefix=f"{n}/")
        ]
    # Roles de KB: uno por alumno, con la etiqueta de la sesión
    role_prefix = kb_role_name(user_name(session, 1))[: -len("01")]
    for r in _iam_pages(iam.list_roles, "Roles"):
        n = r["RoleName"]
        if not n.startswith(role_prefix):
            continue
        if _has_session_tag(iam.get_role(RoleName=n)["Role"].get("Tags", []), session):
            pols = list(_iam_pages(iam.list_role_policies, "PolicyNames", RoleName=n))
            plan.roles.append(RoleItem(n, pols))


def plan_cleanup(session: str, *, iam, s3, bedrock_agent, s3vectors) -> CleanupPlan:
    """Solo lee: nada se borra aquí."""
    plan = CleanupPlan(session)
    protected = _plan_kbs(plan, bedrock_agent)
    _plan_vectors(plan, s3vectors, protected)
    _plan_iam(plan, session, iam, s3)
    return plan


def format_plan(plan: CleanupPlan) -> str:
    """Resumen agrupado con totales. Sin secretos: solo nombres y cuentas."""
    lines = [f"Sesión {plan.session}: esto se va a BORRAR de la cuenta {ACCOUNT_ID}", ""]
    lines.append(f"Bases de conocimiento (KBs): {len(plan.kbs)}")
    for k in plan.kbs:
        lines.append(f"  - {k.id} {k.name} ({len(k.data_sources)} fuentes de datos)")
    lines.append(f"Índices de S3 Vectors: {len(plan.indexes)}")
    for b, i in plan.indexes:
        lines.append(f"  - {b}/{i}")
    lines.append(f"Vector buckets: {len(plan.vector_buckets)}")
    for b in plan.vector_buckets:
        lines.append(f"  - {b}")
    lines.append(f"Objetos de S3 en {DOCS_BUCKET}: {len(plan.objects)}")
    lines.append(f"Usuarios: {len(plan.users)}")
    for u in plan.users:
        lines.append(f"  - {u.name} ({u.access_keys} claves, "
                     f"{'con' if u.login_profile else 'sin'} acceso a consola)")
    lines.append(f"Roles de KB: {len(plan.roles)}")
    for r in plan.roles:
        lines.append(f"  - {r.name}")
    lines.append(f"Grupo: {plan.group or 'no existe'}")
    for w in plan.warnings:
        lines.append(f"AVISO: {w}")
    return "\n".join(lines)


def _step(report, what, fn, *args, **kw):
    """Ejecuta un borrado; un fallo se anota y se sigue. Lo que ya no existe cuenta como hecho."""
    try:
        fn(*args, **kw)
        report.deleted.append(what)
        return True
    except Exception as e:
        if _gone(e):
            report.deleted.append(what)
            return True
        report.failures.append((what, str(e)))
        return False


def _wait_kb_gone(report, agent, kb_id, *, deadline, interval, sleep, clock):
    what = f"esperando a que desaparezca la KB {kb_id}"
    while True:
        try:
            agent.get_knowledge_base(knowledgeBaseId=kb_id)
        except ClientError as e:
            if _code(e) == "ResourceNotFoundException":
                return
            report.failures.append((what, str(e)))
            return
        except Exception as e:
            report.failures.append((what, str(e)))
            return
        if clock() >= deadline:
            report.failures.append((what, "sigue existiendo tras el tiempo máximo de espera"))
            return
        sleep(interval)


def execute(
    plan: CleanupPlan, *, clients: Clients, wait_timeout: float = WAIT_TIMEOUT,
    poll_interval: float = WAIT_INTERVAL, sleep=time.sleep, clock=time.monotonic,
) -> CleanupReport:
    c, r = clients, CleanupReport()
    deadline = clock() + wait_timeout  # un solo plazo para todas las KBs
    for kb in plan.kbs:
        for ds_id, ds_name in kb.data_sources:
            _step(r, f"fuente de datos {ds_name or ds_id} de {kb.id}",
                  c.bedrock_agent.delete_data_source, knowledgeBaseId=kb.id, dataSourceId=ds_id)
    for kb in plan.kbs:
        if _step(r, f"KB {kb.id}", c.bedrock_agent.delete_knowledge_base, knowledgeBaseId=kb.id):
            _wait_kb_gone(r, c.bedrock_agent, kb.id, deadline=deadline,
                          interval=poll_interval, sleep=sleep, clock=clock)
    for bucket, index in plan.indexes:
        _step(r, f"índice {bucket}/{index}", c.s3vectors.delete_index,
              vectorBucketName=bucket, indexName=index)
    for bucket in plan.vector_buckets:
        _step(r, f"vector bucket {bucket}", c.s3vectors.delete_vector_bucket, vectorBucketName=bucket)
    for key in plan.objects:
        _step(r, f"objeto s3://{DOCS_BUCKET}/{key}", c.s3.delete_object, Bucket=DOCS_BUCKET, Key=key)
    for u in plan.users:
        try:
            keys = list(_iam_pages(c.iam.list_access_keys, "AccessKeyMetadata", UserName=u.name))
        except Exception as e:
            r.failures.append((f"claves de {u.name}", str(e)))
            keys = []
        for k in keys:
            _step(r, f"clave de acceso de {u.name}", c.iam.delete_access_key,
                  UserName=u.name, AccessKeyId=k["AccessKeyId"])
    for u in plan.users:
        _step(r, f"acceso a consola de {u.name}", c.iam.delete_login_profile, UserName=u.name)
    if plan.group:
        for u in plan.users:
            _step(r, f"{u.name} fuera del grupo", c.iam.remove_user_from_group,
                  GroupName=plan.group, UserName=u.name)
    for u in plan.users:
        _step(r, f"usuario {u.name}", c.iam.delete_user, UserName=u.name)
    for role in plan.roles:
        done = all([_step(r, f"política {p} de {role.name}", c.iam.delete_role_policy,
                          RoleName=role.name, PolicyName=p) for p in role.policies])
        if done:
            _step(r, f"rol {role.name}", c.iam.delete_role, RoleName=role.name)
        else:
            r.failures.append((f"rol {role.name}", "no se borra: quedan políticas"))
    if plan.group:
        pols_ok = all([_step(r, f"política {p} del grupo", c.iam.delete_group_policy,
                             GroupName=plan.group, PolicyName=p) for p in plan.group_policies])
        if pols_ok:
            _step(r, f"grupo {plan.group}", c.iam.delete_group, GroupName=plan.group)
        else:
            r.failures.append((f"grupo {plan.group}", "no se borra: quedan políticas"))
    return r


def make_clients(profile: str) -> Clients:
    import boto3

    s = boto3.Session(profile_name=profile, region_name=REGION)
    return Clients(
        iam=s.client("iam"), s3=s.client("s3"), bedrock_agent=s.client("bedrock-agent"),
        s3vectors=s.client("s3vectors"), sts=s.client("sts"),
    )


def main(argv=None):
    p = argparse.ArgumentParser(description="Baja del aula del taller")
    p.add_argument("--sesion", required=True)
    p.add_argument("--perfil", default="taller-bedrock")
    args = p.parse_args(argv)
    if not valid_session(args.sesion):
        sys.exit(SESSION_MSG)

    c = make_clients(args.perfil)
    account = c.sts.get_caller_identity()["Account"]
    if account != ACCOUNT_ID:
        sys.exit(f"Cuenta {account} no es la del taller ({ACCOUNT_ID}). Abortado.")

    plan = plan_cleanup(args.sesion, iam=c.iam, s3=c.s3,
                        bedrock_agent=c.bedrock_agent, s3vectors=c.s3vectors)
    print(format_plan(plan))
    if not plan.has_work:
        print("\nNo hay nada que borrar.")
        return 0
    answer = input(f"\nEscribe {CONFIRM_WORD} para continuar: ")
    if answer != CONFIRM_WORD:
        print("Abortado: no se ha borrado nada.")
        return 1

    report = execute(plan, clients=c, poll_interval=WAIT_INTERVAL)
    print(f"\nBorrados: {len(report.deleted)}. Fallos: {len(report.failures)}.")
    for what, err in report.failures:
        print(f"  FALLO {what}: {err}")
    if report.failures:
        print("Revisa los fallos y vuelve a lanzar baja: solo borra lo que quede.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
