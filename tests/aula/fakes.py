"""Dobles en memoria de iam, s3 y sts para probar `provision`."""
from botocore.exceptions import ClientError


def _err(code, op):
    return ClientError({"Error": {"Code": code, "Message": code}}, op)


class FakeSts:
    def __init__(self, account="452654868747"):
        self.account = account

    def get_caller_identity(self):
        return {"Account": self.account}


class FakeS3:
    def __init__(self, log=None, fail_keys=()):
        self.buckets = {}
        self.objects = set()
        self.log, self.fail_keys = log if log is not None else [], set(fail_keys)

    def head_bucket(self, Bucket):
        if Bucket not in self.buckets:
            raise _err("404", "HeadBucket")

    def create_bucket(self, Bucket, **kw):
        self.buckets[Bucket] = {"create": kw}

    def put_public_access_block(self, Bucket, PublicAccessBlockConfiguration):
        self.buckets[Bucket]["pab"] = PublicAccessBlockConfiguration

    def put_bucket_encryption(self, Bucket, ServerSideEncryptionConfiguration):
        self.buckets[Bucket]["enc"] = ServerSideEncryptionConfiguration

    def put_bucket_tagging(self, Bucket, Tagging):
        self.buckets[Bucket]["tags"] = Tagging["TagSet"]

    def put_object(self, Bucket, Key, **kw):
        self.objects.add((Bucket, Key))

    def list_objects_v2(self, Bucket, Prefix="", **kw):
        keys = sorted(k for b, k in self.objects if b == Bucket and k.startswith(Prefix))
        return {"Contents": [{"Key": k} for k in keys], "IsTruncated": False}

    def delete_object(self, Bucket, Key):
        self.log.append(("s3.delete_object", Key))
        if Key in self.fail_keys:
            raise RuntimeError("fallo simulado")
        self.objects.discard((Bucket, Key))


class FakeIam:
    def __init__(self, fail_key_on=None, log=None, fail_delete_user=()):
        self.log = log if log is not None else []
        self.fail_delete_user = set(fail_delete_user)
        self.fail_key_on, self.key_attempts = fail_key_on, 0
        self.users, self.groups, self.roles = {}, {}, {}
        self.keys, self.profiles = [], {}
        self.calls = []

    def get_group(self, GroupName, **kw):
        if GroupName not in self.groups:
            raise _err("NoSuchEntity", "GetGroup")
        users = sorted(self.groups[GroupName]["members"])
        return {"Users": [{"UserName": u} for u in users], "IsTruncated": False}

    def create_group(self, GroupName):
        self.groups[GroupName] = {"policies": {}, "members": set()}

    def put_group_policy(self, GroupName, PolicyName, PolicyDocument):
        self.groups[GroupName]["policies"][PolicyName] = PolicyDocument

    def get_role(self, RoleName):
        if RoleName not in self.roles:
            raise _err("NoSuchEntity", "GetRole")
        return {"Role": {"RoleName": RoleName, "Tags": self.roles[RoleName]["tags"]}}

    def create_role(self, RoleName, AssumeRolePolicyDocument, Tags=()):
        self.roles[RoleName] = {"trust": AssumeRolePolicyDocument, "tags": list(Tags), "policies": {}}

    def put_role_policy(self, RoleName, PolicyName, PolicyDocument):
        self.roles[RoleName]["policies"][PolicyName] = PolicyDocument

    def update_assume_role_policy(self, RoleName, PolicyDocument):
        self.roles[RoleName]["trust"] = PolicyDocument

    def tag_role(self, RoleName, Tags):
        # Como la API: sustituye el valor de las claves que ya existen y añade el resto
        nuevas = {t["Key"] for t in Tags}
        tags = self.roles[RoleName]["tags"]
        tags[:] = [t for t in tags if t["Key"] not in nuevas] + list(Tags)

    def get_user(self, UserName):
        if UserName not in self.users:
            raise _err("NoSuchEntity", "GetUser")
        return {"User": {"UserName": UserName, "Tags": self.users[UserName]}}

    def create_user(self, UserName, Tags=()):
        self.users[UserName] = list(Tags)

    def add_user_to_group(self, GroupName, UserName):
        self.groups[GroupName]["members"].add(UserName)

    def create_login_profile(self, UserName, Password, PasswordResetRequired):
        self.profiles[UserName] = (Password, PasswordResetRequired)

    def get_login_profile(self, UserName):
        if UserName not in self.profiles:
            raise _err("NoSuchEntity", "GetLoginProfile")

    def list_access_keys(self, UserName):
        return {"AccessKeyMetadata": [{"UserName": u, "AccessKeyId": "AKIAFAKE"} for u in self.keys if u == UserName]}

    def create_access_key(self, UserName):
        self.key_attempts += 1
        if self.key_attempts == self.fail_key_on:
            raise RuntimeError("fallo simulado")
        self.keys.append(UserName)
        return {"AccessKey": {"AccessKeyId": f"AKIAFAKE{len(self.keys):04d}", "SecretAccessKey": "s" * 40}}

    # --- listado y borrado (baja) ---
    def list_users(self, **kw):
        return {"Users": [{"UserName": u} for u in sorted(self.users)], "IsTruncated": False}

    def list_roles(self, **kw):
        return {"Roles": [{"RoleName": r} for r in sorted(self.roles)], "IsTruncated": False}

    def list_role_policies(self, RoleName, **kw):
        return {"PolicyNames": sorted(self.roles[RoleName]["policies"]), "IsTruncated": False}

    def delete_role_policy(self, RoleName, PolicyName):
        self.log.append(("iam.delete_role_policy", RoleName))
        del self.roles[RoleName]["policies"][PolicyName]

    def delete_role(self, RoleName):
        self.log.append(("iam.delete_role", RoleName))
        if self.roles[RoleName]["policies"]:
            raise _err("DeleteConflict", "DeleteRole")
        del self.roles[RoleName]

    def list_group_policies(self, GroupName, **kw):
        return {"PolicyNames": sorted(self.groups[GroupName]["policies"]), "IsTruncated": False}

    def delete_group_policy(self, GroupName, PolicyName):
        self.log.append(("iam.delete_group_policy", GroupName))
        del self.groups[GroupName]["policies"][PolicyName]

    def remove_user_from_group(self, GroupName, UserName):
        self.log.append(("iam.remove_user_from_group", UserName))
        self.groups[GroupName]["members"].discard(UserName)

    def delete_group(self, GroupName):
        self.log.append(("iam.delete_group", GroupName))
        g = self.groups[GroupName]
        if g["members"] or g["policies"]:
            raise _err("DeleteConflict", "DeleteGroup")
        del self.groups[GroupName]

    def delete_access_key(self, UserName, AccessKeyId):
        self.log.append(("iam.delete_access_key", UserName))
        self.keys.remove(UserName)

    def delete_login_profile(self, UserName):
        self.log.append(("iam.delete_login_profile", UserName))
        del self.profiles[UserName]

    def delete_user(self, UserName):
        self.log.append(("iam.delete_user", UserName))
        if UserName in self.fail_delete_user:
            raise RuntimeError("fallo simulado")
        if UserName in self.keys or UserName in self.profiles:
            raise _err("DeleteConflict", "DeleteUser")
        del self.users[UserName]


class FakeBedrockAgent:
    """KBs de Bedrock. Borrado asíncrono: tras borrar, el recurso queda en DELETING
    durante `lingering` consultas y luego desaparece. `stuck_*` simulan DELETE_UNSUCCESSFUL.
    `omit_tags` simula que list_tags_for_resource no devuelve `tags` si no hay etiquetas."""

    def __init__(self, log=None, lingering=0, fail_ds=(), stuck_ds=(), stuck_kb=(), omit_tags=False):
        self.log = log if log is not None else []
        self.kbs, self.lingering, self.fail_ds = {}, lingering, set(fail_ds)
        self.stuck_ds, self.stuck_kb, self.omit_tags = set(stuck_ds), set(stuck_kb), omit_tags
        self._deleting = {}
        self.policy_at_delete = {}
        self.update_calls = []

    def add_kb(self, kb_id, *, tags=None, storage=None, sources=("ds1",), managed=False, extra=None):
        self.kbs[kb_id] = {
            "arn": f"arn:aws:bedrock:eu-central-1:452654868747:knowledge-base/{kb_id}",
            "tags": dict(tags or {}), "storage": storage or {"type": "MANAGED"},
            "status": "ACTIVE",
            "sources": {s: {"name": f"fuente-{s}", "status": "AVAILABLE", "policy": "DELETE",
                            "polls": 0, "managed": managed, "extra": dict(extra or {})}
                        for s in sources},
        }

    def list_knowledge_bases(self, **kw):
        return {"knowledgeBaseSummaries": [
            {"knowledgeBaseId": k, "name": f"kb-{k}"} for k in sorted(self.kbs)]}

    def get_knowledge_base(self, knowledgeBaseId):
        self.log.append(("kb.get_knowledge_base", knowledgeBaseId))
        kb = self.kbs.get(knowledgeBaseId)
        if kb and knowledgeBaseId in self._deleting and knowledgeBaseId not in self.stuck_kb:
            self._deleting[knowledgeBaseId] -= 1
            if self._deleting[knowledgeBaseId] < 0:
                del self._deleting[knowledgeBaseId], self.kbs[knowledgeBaseId]
                kb = None
        if kb is None:
            raise _err("ResourceNotFoundException", "GetKnowledgeBase")
        return {"knowledgeBase": {
            "knowledgeBaseId": knowledgeBaseId, "knowledgeBaseArn": kb["arn"],
            "status": kb["status"], "storageConfiguration": kb["storage"]}}

    def list_tags_for_resource(self, resourceArn):
        for kb in self.kbs.values():
            if kb["arn"] == resourceArn:
                return {} if self.omit_tags and not kb["tags"] else {"tags": kb["tags"]}
        raise _err("ResourceNotFoundException", "ListTagsForResource")

    def list_data_sources(self, knowledgeBaseId, **kw):
        return {"dataSourceSummaries": [
            {"dataSourceId": d, "name": v["name"], "status": v["status"]}
            for d, v in self.kbs[knowledgeBaseId]["sources"].items()]}

    def get_data_source(self, knowledgeBaseId, dataSourceId):
        src = self.kbs.get(knowledgeBaseId, {}).get("sources", {}).get(dataSourceId)
        if src and src["status"] == "DELETING" and dataSourceId not in self.stuck_ds:
            src["polls"] -= 1
            if src["polls"] < 0:
                del self.kbs[knowledgeBaseId]["sources"][dataSourceId]
                src = None
        if src is None:
            raise _err("ResourceNotFoundException", "GetDataSource")
        return {"dataSource": {
            "knowledgeBaseId": knowledgeBaseId, "dataSourceId": dataSourceId,
            "name": src["name"], "status": src["status"],
            "dataSourceConfiguration": {
                "type": "MANAGED_KNOWLEDGE_BASE_CONNECTOR" if src["managed"] else "S3"},
            "dataDeletionPolicy": src["policy"], **src["extra"]}}

    def update_data_source(self, knowledgeBaseId, dataSourceId, name, dataSourceConfiguration, **kw):
        self.log.append(("kb.update_data_source", knowledgeBaseId))
        src = self.kbs[knowledgeBaseId]["sources"][dataSourceId]
        policy = kw.get("dataDeletionPolicy", "DELETE")
        if src["managed"] and policy != "DELETE":
            raise _err("ValidationException", "UpdateDataSource")
        self.update_calls.append({"name": name, "dataSourceConfiguration": dataSourceConfiguration, **kw})
        src["policy"] = policy

    def delete_data_source(self, knowledgeBaseId, dataSourceId):
        self.log.append(("kb.delete_data_source", knowledgeBaseId))
        if dataSourceId in self.fail_ds:
            raise RuntimeError("fallo simulado")
        src = self.kbs[knowledgeBaseId]["sources"][dataSourceId]
        self.policy_at_delete[(knowledgeBaseId, dataSourceId)] = src["policy"]
        src["status"] = "DELETING"
        src["polls"] = 1
        if dataSourceId in self.stuck_ds:
            src["status"] = "DELETE_UNSUCCESSFUL"

    def delete_knowledge_base(self, knowledgeBaseId):
        self.log.append(("kb.delete_knowledge_base", knowledgeBaseId))
        if self.kbs[knowledgeBaseId]["sources"]:
            raise _err("ConflictException", "DeleteKnowledgeBase")
        self.kbs[knowledgeBaseId]["status"] = "DELETING"
        if knowledgeBaseId in self.stuck_kb:
            self.kbs[knowledgeBaseId]["status"] = "DELETE_UNSUCCESSFUL"
        self._deleting[knowledgeBaseId] = self.lingering


class FakeS3Vectors:
    def __init__(self, log=None):
        self.log = log if log is not None else []
        self.buckets = {}

    def add_bucket(self, name, *, tags=None, indexes=("idx",)):
        arn = f"arn:aws:s3vectors:eu-central-1:452654868747:bucket/{name}"
        self.buckets[name] = {
            "arn": arn, "tags": dict(tags or {}),
            "indexes": {i: f"{arn}/index/{i}" for i in indexes}}

    def list_vector_buckets(self, **kw):
        return {"vectorBuckets": [
            {"vectorBucketName": n, "vectorBucketArn": b["arn"]}
            for n, b in sorted(self.buckets.items())]}

    def list_indexes(self, vectorBucketName, **kw):
        return {"indexes": [
            {"indexName": i, "indexArn": a, "vectorBucketName": vectorBucketName}
            for i, a in self.buckets[vectorBucketName]["indexes"].items()]}

    def list_tags_for_resource(self, resourceArn):
        for b in self.buckets.values():
            if b["arn"] == resourceArn:
                return {"tags": b["tags"]}
        raise _err("NotFoundException", "ListTagsForResource")

    def delete_index(self, vectorBucketName, indexName):
        self.log.append(("s3v.delete_index", vectorBucketName))
        del self.buckets[vectorBucketName]["indexes"][indexName]

    def delete_vector_bucket(self, vectorBucketName):
        self.log.append(("s3v.delete_vector_bucket", vectorBucketName))
        if self.buckets[vectorBucketName]["indexes"]:
            raise _err("ConflictException", "DeleteVectorBucket")
        del self.buckets[vectorBucketName]
