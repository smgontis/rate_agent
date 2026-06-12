"""
S3 helper tools for the rate-extraction agent.

Bucket name and folder prefixes come from AppConfig.
Key layout: {thread_id}/{role}/{filename}
  role = config.s3_inputs_prefix  ("inputs")  — uploaded source docs
  role = config.s3_outputs_prefix ("outputs") — exported CSVs
"""

from __future__ import annotations

from typing import Tuple

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.config import config

# STS assumed-role credentials (ASIA* key prefix) require Signature V4.
_S3_CONFIG = Config(signature_version="s3v4")


def _s3_client():
    return boto3.client("s3", region_name=config.aws_default_region, config=_S3_CONFIG)


def s3_key(thread_id: str, role: str, filename: str) -> str:
    """Return a deterministic S3 key: {thread_id}/{role}/{filename}."""
    return f"{thread_id}/{role}/{filename}"


def input_key(thread_id: str, filename: str) -> str:
    """Return the S3 key for an uploaded input file."""
    return s3_key(thread_id, config.s3_inputs_prefix, filename)


def output_key(thread_id: str, filename: str) -> str:
    """Return the S3 key for an exported output file."""
    return s3_key(thread_id, config.s3_outputs_prefix, filename)


def generate_presigned_put_url(
    filename: str,
    content_type: str,
    thread_id: str,
    ttl_seconds: int | None = None,
) -> Tuple[str, str]:
    """Generate a presigned PUT URL for a direct browser-to-S3 upload.

    Returns (presigned_put_url, s3_key).
    """
    key = input_key(thread_id, filename)
    ttl = ttl_seconds if ttl_seconds is not None else config.presigned_put_ttl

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
        ExpiresIn=ttl,
        HttpMethod="PUT",
    )
    return url, key


def verify_upload(s3_key: str) -> bool:
    """Return True if s3_key exists in BUCKET_NAME.

    Raises FileNotFoundError when the object does not exist.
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


def generate_presigned_get_url(s3_key: str, ttl_seconds: int | None = None) -> str:
    """Generate a presigned GET URL for s3_key in BUCKET_NAME."""
    ttl = ttl_seconds if ttl_seconds is not None else config.presigned_get_ttl
    s3 = _s3_client()
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": config.bucket_name, "Key": s3_key},
        ExpiresIn=ttl,
    )
