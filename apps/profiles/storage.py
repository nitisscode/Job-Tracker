from io import BytesIO

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from django.conf import settings
from django.core.files.base import ContentFile, File
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


def s3_client():
    return boto3.client(
        "s3",
        region_name=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL_S3 or None,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


@deconstructible
class S3Storage(Storage):
    """S3-compatible object storage. Production uses the Neon bucket."""

    def __init__(self, bucket=None, prefix=""):
        self.bucket = bucket or settings.AWS_S3_BUCKET
        self.prefix = prefix

    def _key(self, name: str) -> str:
        if self.prefix:
            return f"{self.prefix.rstrip('/')}/{name.lstrip('/')}"
        return name.lstrip("/")

    def _save(self, name, content):
        if hasattr(content, "seek"):
            content.seek(0)
        body = content.read() if hasattr(content, "read") else content
        extra = {}
        content_type = getattr(content, "content_type", None)
        if content_type:
            extra["ContentType"] = content_type
        s3_client().put_object(Bucket=self.bucket, Key=self._key(name), Body=body, **extra)
        return name

    def _open(self, name, mode="rb"):
        response = s3_client().get_object(Bucket=self.bucket, Key=self._key(name))
        return File(BytesIO(response["Body"].read()), name=name)

    def exists(self, name):
        try:
            s3_client().head_object(Bucket=self.bucket, Key=self._key(name))
        except ClientError as exc:
            if exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 404 or exc.response.get(
                "Error", {}
            ).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                return False
            raise
        return True

    def delete(self, name):
        s3_client().delete_object(Bucket=self.bucket, Key=self._key(name))

    def size(self, name):
        response = s3_client().head_object(Bucket=self.bucket, Key=self._key(name))
        return int(response["ContentLength"])

    def url(self, name):
        return s3_client().generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": self._key(name)},
            ExpiresIn=settings.AWS_S3_PRESIGNED_EXPIRES,
        )


@deconstructible
class DatabaseStorage(Storage):
    def _model(self):
        from .models import StoredFile

        return StoredFile

    def _open(self, name, mode="rb"):
        stored = self._model().objects.filter(name=name).first()
        if stored is None:
            raise FileNotFoundError(name)
        return ContentFile(bytes(stored.content), name=name)

    def _save(self, name, content):
        content.seek(0)
        self._model().objects.create(name=name, content=content.read())
        return name

    def exists(self, name):
        return self._model().objects.filter(name=name).exists()

    def delete(self, name):
        self._model().objects.filter(name=name).delete()

    def size(self, name):
        stored = self._model().objects.filter(name=name).first()
        if stored is None:
            raise FileNotFoundError(name)
        return len(stored.content)
