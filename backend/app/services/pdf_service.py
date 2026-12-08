from dataclasses import dataclass

import pymupdf

from app.core.config import settings
from app.core.errors import AppError


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractedPdf:
    pages: list[PageText]
    text: str
    char_count: int


def extract_text(pdf_bytes: bytes) -> ExtractedPdf:
    """Extract per-page text and reject PDFs without a usable text layer."""
    try:
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise AppError("INVALID_PDF", "Password-protected PDFs are not supported", 422)
            pages = [
                PageText(page_number=index + 1, text=page.get_text("text").strip())
                for index, page in enumerate(pdf)
            ]
    except AppError:
        raise
    except Exception as exc:
        raise AppError("INVALID_PDF", "The stored file is not a readable PDF", 422) from exc

    char_count = sum(len(page.text) for page in pages)
    if char_count < settings.MIN_TEXT_LENGTH:
        raise AppError(
            "NO_TEXT_LAYER",
            "This PDF has no extractable text layer. Scanned documents are not supported.",
            422,
        )

    text = "\n\n".join(f"[Page {page.page_number}]\n{page.text}" for page in pages if page.text)
    return ExtractedPdf(
        pages=pages,
        text=text[: settings.MAX_SUMMARY_CHARS],
        char_count=char_count,
    )
