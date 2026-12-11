import json
import logging

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.schemas.summary import SummaryPayload
from app.services import quota_service

logger = logging.getLogger(__name__)

SUMMARY_PROMPT = """You are a document analyst. Read the document text below and produce a
faithful summary. Rules:
- Write the summary in Thai, keeping proper nouns and technical terms as they appear.
- The summary must be 3-6 sentences and only use information present in the document.
- Provide 3-7 key points as short Thai bullet strings.
- Never invent deadlines, numbers, names, or action items that are not in the text.
- If the document has no clear information for a point, omit that point.

Document text:
---
{text}
---
"""

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "summary": {"type": "STRING"},
        "key_points": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": ["summary", "key_points"],
}


class AITransientError(Exception):
    """Provider/network failure that may succeed on retry."""


class AIPermanentError(Exception):
    """Configuration or request failure that retrying cannot fix."""


def request_structured(
    prompt: str,
    schema: dict,
    *,
    system_instruction: str | None = None,
    temperature: float = 0.2,
) -> str:
    """Call Gemini with a response schema and return the raw JSON text."""
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key or api_key.startswith("replace_me"):
        raise AIPermanentError("Gemini API key is not configured")

    quota_service.consume(quota_service.GENERATION)

    url = f"{settings.GEMINI_API_BASE.rstrip('/')}/models/{settings.GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
            "responseSchema": schema,
        },
    }
    if system_instruction:
        payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

    try:
        response = httpx.post(
            url,
            json=payload,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            timeout=settings.GEMINI_TIMEOUT_SECONDS,
        )
    except httpx.HTTPError as exc:
        raise AITransientError(f"Gemini request failed: {type(exc).__name__}") from exc

    if response.status_code == 429 or response.status_code >= 500:
        if response.status_code == 429:
            # The provider says the real quota is gone: stop for today.
            quota_service.trip("provider_429")
        logger.warning(
            "gemini_transient_error",
            extra={"extra_fields": {"status_code": response.status_code}},
        )
        raise AITransientError(f"Gemini returned HTTP {response.status_code}")

    if response.status_code >= 400:
        logger.error(
            "gemini_permanent_error",
            extra={"extra_fields": {"status_code": response.status_code}},
        )
        raise AIPermanentError(f"Gemini rejected the request (HTTP {response.status_code})")

    try:
        body = response.json()
        return body["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise AITransientError("Gemini returned an unexpected response") from exc


def generate_summary(text: str) -> SummaryPayload:
    """Call Gemini and validate its structured summary response."""
    raw_text = request_structured(SUMMARY_PROMPT.format(text=text), RESPONSE_SCHEMA)
    return parse_structured(raw_text, SummaryPayload)


def parse_structured[ModelT: BaseModel](raw_text: str, model: type[ModelT]) -> ModelT:
    """Parse a JSON object, tolerating fenced or prose-wrapped responses."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    try:
        return model.model_validate_json(cleaned)
    except ValidationError as exc:
        # Some models wrap the object in prose; try the outermost JSON object.
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                return model.model_validate(json.loads(cleaned[start : end + 1]))
            except (ValidationError, ValueError) as inner_exc:
                raise AITransientError("Gemini returned invalid structured output") from inner_exc
        raise AITransientError("Gemini returned invalid structured output") from exc


def _parse_summary(raw_text: str) -> SummaryPayload:
    return parse_structured(raw_text, SummaryPayload)
