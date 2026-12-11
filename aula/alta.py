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
    ACCOUNT_ID, DOCS_BUCKET, KB_ROLE, PERMANENT_TAG, REGION, group_name, user_name,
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


def _ensure_role(iam, account: str):
    try:
        iam.get_role(RoleName=KB_ROLE)
    except ClientError as e:
        if not _missing(e):
            raise
        iam.create_role(
            RoleName=KB_ROLE,
            AssumeRolePolicyDocument=json.dumps(kb_role_trust(account)),
            Tags=TAGS,
        )
    iam.put_role_policy(
        RoleName=KB_ROLE, PolicyName="kb-permisos",
        PolicyDocument=json.dumps(kb_role_policy(account, REGION)),
    )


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


def provision(session: str, count: int, *, iam, s3, sts) -> list[StudentCredentials]:
    account = sts.get_caller_identity()["Account"]
    if account != ACCOUNT_ID:
        sys.exit(f"Cuenta {account} no es la del taller ({ACCOUNT_ID}). Abortado.")
    _ensure_bucket(s3)
    _ensure_role(iam, account)
    group = _ensure_group(iam, session, account)

    result = []
    for n in range(1, count + 1):
        user = user_name(session, n)
        prefix = f"s3://{DOCS_BUCKET}/{user}/"
        try:
            iam.get_user(UserName=user)
            existed = True
        except ClientError as e:
            if not _missing(e):
                raise
            existed = False
        s3.put_object(Bucket=DOCS_BUCKET, Key=f"{user}/", Body=b"")
        if existed:
            iam.add_user_to_group(GroupName=group, UserName=user)
            result.append(StudentCredentials(user, "", "", "", prefix))
            continue
        iam.create_user(UserName=user, Tags=TAGS)
        iam.add_user_to_group(GroupName=group, UserName=user)
        password = new_password()
        iam.create_login_profile(UserName=user, Password=password, PasswordResetRequired=False)
        key = iam.create_access_key(UserName=user)["AccessKey"]
        result.append(
            StudentCredentials(user, password, key["AccessKeyId"], key["SecretAccessKey"], prefix)
        )
    return result


def write_sheet(base: Path, session: str, students: list[StudentCredentials]) -> Path:
    out_dir = Path(base) / session
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(out_dir, 0o700)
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

    iam, s3, sts = make_clients(args.perfil)
    students = provision(args.sesion, args.alumnos, iam=iam, s3=s3, sts=sts)
    created = [s for s in students if s.access_key_id]
    skipped = len(students) - len(created)
    print(f"Usuarios creados: {len(created)}")
    print(f"Usuarios que ya existían (sin clave nueva): {skipped}")
    if created:
        path = write_sheet(OUT_DIR, args.sesion, students)
        print(f"Hojas con credenciales: {path}")
    else:
        print("No hay credenciales nuevas: no se genera hoja.")


if __name__ == "__main__":
    main()
