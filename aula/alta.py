"""Alta del aula: usuarios, grupo, bucket de documentos y rol de la KB.

Uso: uv run python -m aula.alta --sesion <id> --alumnos <N> [--perfil taller-bedrock]
"""
import argparse
import json
import os
import re
import secrets
import string
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from botocore.exceptions import ClientError

from aula.naming import (
    ACCOUNT_ID, DOCS_BUCKET, PERMANENT_TAG, REGION, SESSION_TAG_KEY, group_name,
    kb_role_name, user_name,
)
from aula.policy import kb_role_policy, kb_role_trust, student_policy
from aula.sheet import render_sheets

OUT_DIR = Path(__file__).parent / "salida"
SYMBOLS = "!@#$%^&*-_=+"
TAGS = [{"Key": PERMANENT_TAG[0], "Value": PERMANENT_TAG[1]}]


@dataclass
class StudentCredentials:
    user: str
    password: str
    access_key_id: str
    secret_access_key: str
    s3_prefix: str
    kb_role: str = ""


def new_password() -> str:
    """16 caracteres con mayúscula, minúscula, dígito y símbolo (política de IAM por defecto)."""
    pools = [string.ascii_uppercase, string.ascii_lowercase, string.digits, SYMBOLS]
    allchars = "".join(pools)
    chars = [secrets.choice(p) for p in pools]
    chars += [secrets.choice(allchars) for _ in range(16 - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _missing(e: ClientError) -> bool:
    return e.response["Error"]["Code"] in ("NoSuchEntity", "404", "NoSuchBucket", "NotFound")


def _ensure_bucket(s3):
    try:
        s3.head_bucket(Bucket=DOCS_BUCKET)
    except ClientError as e:
        if not _missing(e):
            raise
        s3.create_bucket(
            Bucket=DOCS_BUCKET,
            CreateBucketConfiguration={"LocationConstraint": REGION},
        )
    s3.put_public_access_block(
        Bucket=DOCS_BUCKET,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True, "IgnorePublicAcls": True,
            "BlockPublicPolicy": True, "RestrictPublicBuckets": True,
        },
    )
    s3.put_bucket_encryption(
        Bucket=DOCS_BUCKET,
        ServerSideEncryptionConfiguration={
            "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]
        },
    )
    s3.put_bucket_tagging(Bucket=DOCS_BUCKET, Tagging={"TagSet": TAGS})


def _ensure_role(iam, account: str, user: str, session: str):
    """Un rol de KB por alumno, con etiqueta de sesión (NO permanente) para poder borrarlo."""
    role = kb_role_name(user)
    try:
        iam.get_role(RoleName=role)
    except ClientError as e:
        if not _missing(e):
            raise
        iam.create_role(
            RoleName=role,
            AssumeRolePolicyDocument=json.dumps(kb_role_trust(account)),
            Tags=[{"Key": SESSION_TAG_KEY, "Value": session}],
        )
    iam.put_role_policy(
        RoleName=role, PolicyName="kb-permisos",
        PolicyDocument=json.dumps(kb_role_policy(account, REGION, user)),
    )
    return role


def _ensure_group(iam, session: str, account: str) -> str:
    group = group_name(session)
    try:
        iam.get_group(GroupName=group)
    except ClientError as e:
        if not _missing(e):
            raise
        iam.create_group(GroupName=group)
    iam.put_group_policy(
        GroupName=group, PolicyName="alumno",
        PolicyDocument=json.dumps(student_policy(account, REGION)),
    )
    return group


def provision(
    session: str, count: int, *, iam, s3, sts, collected: list | None = None
) -> list[StudentCredentials]:
    """Crea lo que falte. `collected` se rellena sobre la marcha: si algo falla,
    quien llama conserva las credenciales ya creadas."""
    account = sts.get_caller_identity()["Account"]
    if account != ACCOUNT_ID:
        sys.exit(f"Cuenta {account} no es la del taller ({ACCOUNT_ID}). Abortado.")
    result = collected if collected is not None else []
    _ensure_bucket(s3)
    group = _ensure_group(iam, session, account)

    for n in range(1, count + 1):
        user = user_name(session, n)
        cred = StudentCredentials(
            user, "", "", "", f"s3://{DOCS_BUCKET}/{user}/", kb_role_name(user)
        )
        result.append(cred)
        try:
            iam.get_user(UserName=user)
        except ClientError as e:
            if not _missing(e):
                raise
            iam.create_user(UserName=user, Tags=[{"Key": SESSION_TAG_KEY, "Value": session}])
        iam.add_user_to_group(GroupName=group, UserName=user)
        _ensure_role(iam, account, user, session)
        s3.put_object(Bucket=DOCS_BUCKET, Key=f"{user}/", Body=b"")
        # Se decide por estado: solo se crea lo que falta
        try:
            iam.get_login_profile(UserName=user)
        except ClientError as e:
            if not _missing(e):
                raise
            password = new_password()
            iam.create_login_profile(UserName=user, Password=password, PasswordResetRequired=False)
            cred.password = password
        if not iam.list_access_keys(UserName=user)["AccessKeyMetadata"]:
            key = iam.create_access_key(UserName=user)["AccessKey"]
            cred.access_key_id = key["AccessKeyId"]
            cred.secret_access_key = key["SecretAccessKey"]
    return result


def _has_new(s: StudentCredentials) -> bool:
    return bool(s.password or s.access_key_id)


def prepare_out_dir(base: Path, session: str) -> Path:
    out_dir = Path(base) / session
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(out_dir, 0o700)
    return out_dir


def write_sheet(base: Path, session: str, students: list[StudentCredentials]) -> Path:
    out_dir = prepare_out_dir(base, session)
    path = out_dir / "hojas.html"
    if path.exists():
        # No pisar hojas anteriores: contienen claves que no se pueden recuperar
        path = out_dir / f"hojas-{int(time.time())}.html"
    html = render_sheets(
        students, f"https://{ACCOUNT_ID}.signin.aws.amazon.com/console", REGION
    )
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(html)
    os.chmod(path, 0o600)
    return path


def make_clients(profile: str):
    import boto3

    sess = boto3.Session(profile_name=profile, region_name=REGION)
    return sess.client("iam"), sess.client("s3"), sess.client("sts")


def main(argv=None):
    p = argparse.ArgumentParser(description="Alta del aula del taller")
    p.add_argument("--sesion", required=True)
    p.add_argument("--alumnos", required=True, type=int)
    p.add_argument("--perfil", default="taller-bedrock")
    args = p.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", args.sesion):
        sys.exit("La sesión solo admite minúsculas, dígitos y guiones (máx. 31).")
    if not 1 <= args.alumnos <= 99:
        sys.exit("El número de alumnos debe estar entre 1 y 99.")

    prepare_out_dir(OUT_DIR, args.sesion)  # antes de tocar IAM
    iam, s3, sts = make_clients(args.perfil)
    students: list[StudentCredentials] = []
    try:
        provision(args.sesion, args.alumnos, iam=iam, s3=s3, sts=sts, collected=students)
    finally:
        # Las credenciales solo existen ahora: se guardan aunque haya fallado algo
        created = [s for s in students if _has_new(s)]
        print(f"Usuarios con credenciales nuevas: {len(created)}")
        print(f"Usuarios sin credenciales nuevas: {len(students) - len(created)}")
        if created:
            path = write_sheet(OUT_DIR, args.sesion, students)
            print(f"Hojas con credenciales: {path}")
        else:
            print("No hay credenciales nuevas: no se genera hoja.")


if __name__ == "__main__":
    main()
