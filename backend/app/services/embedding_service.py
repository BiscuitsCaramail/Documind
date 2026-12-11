import logging
from typing import Literal

import httpx

from app.core.config import settings
from app.services import quota_service
from app.services.gemini_service import AIPermanentError, AITransientError

logger = logging.getLogger(__name__)

TaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]
BATCH_SIZE = 32


def _api_key() -> str:
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key or api_key.startswith("replace_me"):
        raise AIPermanentError("Gemini API key is not configured")
    return api_key


def embed_texts(texts: list[str], task_type: TaskType = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    """Embed texts in batches, preserving order and validating the dimension."""
    if not texts:
        return []

    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        vectors.extend(_embed_batch(batch, task_type))

    _validate_dimensions(vectors)
    return vectors


def _validate_dimensions(vectors: list[list[float]]) -> None:
    for vector in vectors:
        if len(vector) != settings.EMBEDDING_DIMENSION:
            raise AITransientError(
                "Embedding dimension does not match EMBEDDING_DIMENSION "
                f"({len(vector)} != {settings.EMBEDDING_DIMENSION})"
            )


def embed_query(text: str) -> list[float]:
    """Embed a user question for retrieval."""
    return embed_texts([text], task_type="RETRIEVAL_QUERY")[0]


def _embed_batch(texts: list[str], task_type: TaskType) -> list[list[float]]:
    # Counted per text: that is the unit the provider meters, and it keeps the
    # daily budget meaningful for 32-item batches.
    quota_service.consume(quota_service.EMBEDDING, amount=len(texts))

    model = settings.EMBEDDING_MODEL
    url = f"{settings.GEMINI_API_BASE.rstrip('/')}/models/{model}:batchEmbedContents"
    payload = {
        "requests": [
            {
                "model": f"models/{model}",
                "content": {"parts": [{"text": text}]},
                "taskType": task_type,
                "outputDimensionality": settings.EMBEDDING_DIMENSION,
            }
            for text in texts
        ]
    }

    try:
        response = httpx.post(
            url,
            json=payload,
            headers={"x-goog-api-key": _api_key(), "Content-Type": "application/json"},
            timeout=settings.GEMINI_TIMEOUT_SECONDS,
        )
    except httpx.HTTPError as exc:
        raise AITransientError(f"Embedding request failed: {type(exc).__name__}") from exc

    if response.status_code == 429 or response.status_code >= 500:
        if response.status_code == 429:
            quota_service.trip("provider_429")
        logger.warning(
            "embedding_transient_error",
            extra={"extra_fields": {"status_code": response.status_code}},
        )
        raise AITransientError(f"Embedding API returned HTTP {response.status_code}")

    if response.status_code >= 400:
        logger.error(
            "embedding_permanent_error",
            extra={"extra_fields": {"status_code": response.status_code}},
        )
        raise AIPermanentError(f"Embedding API rejected the request (HTTP {response.status_code})")

    try:
        body = response.json()
        return [item["values"] for item in body["embeddings"]]
    except (KeyError, TypeError, ValueError) as exc:
        raise AITransientError("Embedding API returned an unexpected response") from exc
