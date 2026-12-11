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
    def __init__(self):
        self.buckets = {}
        self.objects = set()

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


class FakeIam:
    def __init__(self, fail_key_on=None):
        self.fail_key_on, self.key_attempts = fail_key_on, 0
        self.users, self.groups, self.roles = {}, {}, {}
        self.keys, self.profiles = [], {}
        self.calls = []

    def get_group(self, GroupName):
        if GroupName not in self.groups:
            raise _err("NoSuchEntity", "GetGroup")

    def create_group(self, GroupName):
        self.groups[GroupName] = {"policies": {}, "members": set()}

    def put_group_policy(self, GroupName, PolicyName, PolicyDocument):
        self.groups[GroupName]["policies"][PolicyName] = PolicyDocument

    def get_role(self, RoleName):
        if RoleName not in self.roles:
            raise _err("NoSuchEntity", "GetRole")

    def create_role(self, RoleName, AssumeRolePolicyDocument, Tags=()):
        self.roles[RoleName] = {"trust": AssumeRolePolicyDocument, "tags": list(Tags), "policies": {}}

    def put_role_policy(self, RoleName, PolicyName, PolicyDocument):
        self.roles[RoleName]["policies"][PolicyName] = PolicyDocument

    def get_user(self, UserName):
        if UserName not in self.users:
            raise _err("NoSuchEntity", "GetUser")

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
        return {"AccessKeyMetadata": [{"UserName": u} for u in self.keys if u == UserName]}

    def create_access_key(self, UserName):
        self.key_attempts += 1
        if self.key_attempts == self.fail_key_on:
            raise RuntimeError("fallo simulado")
        self.keys.append(UserName)
        return {"AccessKey": {"AccessKeyId": f"AKIAFAKE{len(self.keys):04d}", "SecretAccessKey": "s" * 40}}
