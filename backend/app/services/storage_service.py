"""
Storage service — S3-compatible (MinIO) object storage abstraction.
Falls back to local filesystem when S3 is not configured.
"""

import logging
import os

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings
from app.services.artifact_paths import analysis_output_dir, object_key

logger = logging.getLogger(__name__)

_s3_client = None


def _get_client():
    """Lazy-initialize the S3 client."""
    global _s3_client
    if _s3_client is not None:
        return _s3_client

    settings = get_settings()
    if not settings.s3_endpoint_url:
        return None

    _s3_client = boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
    )

    # Ensure bucket exists
    try:
        _s3_client.head_bucket(Bucket=settings.s3_bucket)
    except ClientError:
        _s3_client.create_bucket(Bucket=settings.s3_bucket)
        logger.info(f"Created S3 bucket: {settings.s3_bucket}")

    return _s3_client


def is_s3_enabled() -> bool:
    """Check whether S3 storage is configured."""
    settings = get_settings()
    return bool(settings.s3_endpoint_url)


def upload_file(local_path: str, object_key: str) -> bool:
    """
    Upload a local file to S3.
    Returns True on success, False if S3 is not configured.
    """
    client = _get_client()
    if client is None:
        return False

    settings = get_settings()
    content_type = "text/csv"
    if object_key.endswith(".zip"):
        content_type = "application/zip"

    try:
        client.upload_file(
            local_path,
            settings.s3_bucket,
            object_key,
            ExtraArgs={"ContentType": content_type},
        )
        logger.info(f"Uploaded {object_key} to S3")
        return True
    except ClientError as e:
        logger.error(f"S3 upload failed for {object_key}: {e}")
        return False


def download_file(object_key: str) -> bytes | None:
    """
    Download a file from S3. Returns bytes or None.
    """
    client = _get_client()
    if client is None:
        return None

    settings = get_settings()
    try:
        response = client.get_object(Bucket=settings.s3_bucket, Key=object_key)
        return response["Body"].read()
    except ClientError as e:
        logger.error(f"S3 download failed for {object_key}: {e}")
        return None


def generate_presigned_url(object_key: str, expires_in: int = 3600) -> str | None:
    """
    Generate a presigned download URL.
    Returns None if S3 is not configured.
    """
    client = _get_client()
    if client is None:
        return None

    settings = get_settings()
    try:
        url = client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.s3_bucket, "Key": object_key},
            ExpiresIn=expires_in,
        )
        return url
    except ClientError as e:
        logger.error(f"Presigned URL generation failed: {e}")
        return None


def delete_analysis_outputs(analysis) -> bool:
    """
    Delete all S3 objects for an analysis.
    Returns True on success, False if S3 is not configured or on error.
    """
    client = _get_client()
    if client is None:
        return False

    settings = get_settings()
    prefixes = [
        object_key(analysis, ""),
        f"analysis_{analysis.id}/",
    ]
    try:
        deleted = 0
        for prefix in dict.fromkeys(prefixes):
            response = client.list_objects_v2(Bucket=settings.s3_bucket, Prefix=prefix)
            objects = response.get("Contents", [])
            if objects:
                client.delete_objects(
                    Bucket=settings.s3_bucket,
                    Delete={"Objects": [{"Key": obj["Key"]} for obj in objects]},
                )
                deleted += len(objects)
        if deleted:
            logger.info(f"Deleted {deleted} S3 objects for analysis {analysis.id}")
        return True
    except ClientError as e:
        logger.error(f"S3 delete failed for analysis {analysis.id}: {e}")
        return False


def upload_analysis_outputs(analysis, output_dir: str) -> bool:
    """
    Upload all CSV/ZIP files for an analysis to S3.
    """
    if not is_s3_enabled():
        return False

    analysis_dir = analysis_output_dir(output_dir, analysis)
    if not os.path.isdir(analysis_dir):
        return False

    success = True
    for filename in os.listdir(analysis_dir):
        local_path = os.path.join(analysis_dir, filename)
        if os.path.isfile(local_path):
            key = object_key(analysis, filename)
            if not upload_file(local_path, key):
                success = False

    return success
