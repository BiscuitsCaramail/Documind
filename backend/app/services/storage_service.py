import boto3
from botocore.client import BaseClient
from botocore.config import Config

from app.core.config import settings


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
        ),
    )
