"""
S3 helper tools for the rate-extraction agent.

Provides presigned PUT URL generation, upload verification, and presigned
GET URL generation.  Bucket name comes from AppConfig (BUCKET_NAME env var).
"""

from __future__ import annotations

from typing import Tuple

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.config import config

# STS assumed-role credentials (ASIA* key prefix) require Signature V4.
# Without this boto3 defaults to V2 and S3 returns 403 on the presigned PUT.
_S3_CONFIG = Config(signature_version="s3v4")


def _s3_client():
    return boto3.client("s3", region_name="us-east-1", config=_S3_CONFIG)


def s3_key(thread_id: str, role: str, filename: str) -> str:
    """Return a deterministic S3 key scoped to a session thread.

    role is "inputs" for uploaded source docs, "outputs" for exported CSVs.
    """
    return f"{thread_id}/{role}/{filename}"


def generate_presigned_put_url(
    filename: str,
    content_type: str,
    thread_id: str,
    ttl_seconds: int = 300,
) -> Tuple[str, str]:
    """
    Generate a presigned PUT URL for a direct browser-to-S3 upload.

    Returns
    -------
    (presigned_put_url, s3_key)
    """
    key = s3_key(thread_id, "inputs", filename)

    s3 = _s3_client()
    # ContentType excluded from Params — baking it into the signature forces
    # the browser PUT to send an exact match, which causes 403 when file.type
    # is empty or differs (common with .xlsx in some browsers).
    url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": config.bucket_name,
            "Key": key,
        },
        ExpiresIn=ttl_seconds,
        HttpMethod="PUT",
    )
    return url, key


def verify_upload(s3_key: str) -> bool:
    """
    Return True if *s3_key* exists in BUCKET_NAME.

    Raises
    ------
    FileNotFoundError
        When the object does not exist (404 from head_object).
    """
    s3 = _s3_client()
    try:
        s3.head_object(Bucket=config.bucket_name, Key=s3_key)
        return True
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "")
        if error_code in ("404", "NoSuchKey"):
            raise FileNotFoundError(
                f"Object not found in bucket '{config.bucket_name}': {s3_key}"
            ) from exc
        raise


def generate_presigned_get_url(s3_key: str, ttl_seconds: int = 86400) -> str:
    """Generate a 24-hour presigned GET URL for *s3_key* in BUCKET_NAME."""
    s3 = _s3_client()
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": config.bucket_name, "Key": s3_key},
        ExpiresIn=ttl_seconds,
    )
