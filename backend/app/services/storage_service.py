from typing import BinaryIO

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings
from app.core.errors import AppError


def build_s3_client() -> BaseClient:
    """Create an S3-compatible client for S3Mock (dev) or R2/S3 (prod)."""
    return boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        region_name=settings.S3_REGION,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        config=Config(
            connect_timeout=2,
            read_timeout=2,
            retries={"max_attempts": 0},
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            # S3Mock does not implement the newer default checksum behaviour.
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def upload_pdf(fileobj: BinaryIO, storage_key: str) -> None:
    """Store a PDF stream in the configured bucket."""
    client = build_s3_client()
    try:
        client.upload_fileobj(
            fileobj,
            settings.S3_BUCKET,
            storage_key,
            ExtraArgs={"ContentType": "application/pdf"},
        )
    except (BotoCoreError, ClientError) as exc:
        raise AppError("STORAGE_ERROR", "Could not store the uploaded file", 503) from exc


def open_pdf(storage_key: str):
    """Return a streaming body for a stored PDF."""
    client = build_s3_client()
    try:
        response = client.get_object(Bucket=settings.S3_BUCKET, Key=storage_key)
    except (BotoCoreError, ClientError) as exc:
        raise AppError("STORAGE_ERROR", "Could not read the stored file", 503) from exc

    return response["Body"]


def download_pdf_bytes(storage_key: str) -> bytes:
    """Download a stored PDF into memory for processing."""
    body = open_pdf(storage_key)
    try:
        return body.read()
    finally:
        body.close()


def delete_pdf(storage_key: str) -> None:
    """Delete a stored PDF. Callers decide whether failures are fatal."""
    client = build_s3_client()
    client.delete_object(Bucket=settings.S3_BUCKET, Key=storage_key)
