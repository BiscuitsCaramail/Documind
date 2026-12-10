import os
from urllib.parse import urlsplit, urlunsplit

import boto3
import psycopg
import pytest
import redis
from app.core.config import settings
from botocore.config import Config
from botocore.exceptions import ClientError
from sqlalchemy import text
from sqlalchemy.engine import make_url

TEST_DATABASE_NAME = "documind_test"
TEST_S3_BUCKET = "documind-test-files"


def _build_test_urls() -> tuple[str, str]:
    database_url = make_url(settings.DATABASE_URL)
    admin_url = database_url.set(database="postgres", drivername="postgresql")
    admin_dsn = admin_url.render_as_string(hide_password=False)

    with psycopg.connect(admin_dsn, autocommit=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (TEST_DATABASE_NAME,),
        ).fetchone()
        if exists is None:
            connection.execute(f'CREATE DATABASE "{TEST_DATABASE_NAME}"')

    test_database_url = database_url.set(database=TEST_DATABASE_NAME).render_as_string(
        hide_password=False
    )

    redis_parts = urlsplit(settings.REDIS_URL)
    test_redis_url = urlunsplit(redis_parts._replace(path="/15"))
    return test_database_url, test_redis_url


def _build_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        region_name=settings.S3_REGION,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def _ensure_test_bucket() -> None:
    client = _build_s3_client()
    try:
        client.create_bucket(Bucket=TEST_S3_BUCKET)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code not in {"BucketAlreadyExists", "BucketAlreadyOwnedByYou"}:
            raise


def _clear_test_bucket() -> None:
    client = _build_s3_client()
    paginator = client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=TEST_S3_BUCKET):
        keys = [{"Key": item["Key"]} for item in page.get("Contents", [])]
        if keys:
            client.delete_objects(Bucket=TEST_S3_BUCKET, Delete={"Objects": keys})


TEST_DATABASE_URL, TEST_REDIS_URL = _build_test_urls()

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["REDIS_URL"] = TEST_REDIS_URL
os.environ["S3_BUCKET"] = TEST_S3_BUCKET
settings.DATABASE_URL = TEST_DATABASE_URL
settings.REDIS_URL = TEST_REDIS_URL
settings.S3_BUCKET = TEST_S3_BUCKET

import app.models  # noqa: E402, F401
from app.database import Base, engine  # noqa: E402

with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS citext"))
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
Base.metadata.create_all(bind=engine)

_ensure_test_bucket()


@pytest.fixture(scope="session", autouse=True)
def _drop_test_database():
    yield

    engine.dispose()
    database_url = make_url(TEST_DATABASE_URL)
    admin_dsn = database_url.set(database="postgres", drivername="postgresql").render_as_string(
        hide_password=False
    )
    with psycopg.connect(admin_dsn, autocommit=True) as connection:
        connection.execute(f'DROP DATABASE IF EXISTS "{TEST_DATABASE_NAME}" WITH (FORCE)')


@pytest.fixture(autouse=True)
def _clean_state():
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE TABLE notifications, chat_messages, chat_sessions, "
                "document_chunks, tasks, summaries, documents, refresh_tokens, users CASCADE"
            )
        )

    redis_client = redis.Redis.from_url(TEST_REDIS_URL)
    redis_client.flushdb()
    redis_client.close()
    _clear_test_bucket()

    yield


@pytest.fixture(autouse=True)
def _stub_embeddings(monkeypatch):
    """Keep normal tests offline; RAG tests override this with their own vectors."""
    from app.services import embedding_service

    def fake_embed_texts(texts, task_type="RETRIEVAL_DOCUMENT"):
        return [[1.0] + [0.0] * (settings.EMBEDDING_DIMENSION - 1) for _ in texts]

    monkeypatch.setattr(embedding_service, "embed_texts", fake_embed_texts)


@pytest.fixture
def client():
    from app.main import app
    from fastapi.testclient import TestClient

    with TestClient(app, base_url="http://localhost") as test_client:
        yield test_client


def register_user(client, *, email: str = "user@example.com", password: str = "Password123!"):
    return client.post(
        "/api/v1/auth/register",
        json={"name": "Test User", "email": email, "password": password},
    )
