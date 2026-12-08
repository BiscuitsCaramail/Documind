import os
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
import redis
from app.core.config import settings
from sqlalchemy import text
from sqlalchemy.engine import make_url

TEST_DATABASE_NAME = "documind_test"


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


TEST_DATABASE_URL, TEST_REDIS_URL = _build_test_urls()

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["REDIS_URL"] = TEST_REDIS_URL
settings.DATABASE_URL = TEST_DATABASE_URL
settings.REDIS_URL = TEST_REDIS_URL

import app.models  # noqa: E402, F401
from app.database import Base, engine  # noqa: E402

with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS citext"))
Base.metadata.create_all(bind=engine)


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
        connection.execute(text("TRUNCATE TABLE refresh_tokens, users CASCADE"))

    redis_client = redis.Redis.from_url(TEST_REDIS_URL)
    redis_client.flushdb()
    redis_client.close()

    yield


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
