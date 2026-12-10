"""Backfill retrieval chunks for documents processed before v1.1 (RAG).

Documents processed by the v1.1 worker already have chunks. Older completed
documents do not, so chat returns ``DOCUMENT_NOT_INDEXED`` until they are
reindexed. This script re-extracts the PDF text and rebuilds the embeddings.

Usage (from the backend directory, with GEMINI_API_KEY configured in ../.env):

    .\\.venv\\Scripts\\python.exe scripts/reindex_documents.py --dry-run
    .\\.venv\\Scripts\\python.exe scripts/reindex_documents.py
    .\\.venv\\Scripts\\python.exe scripts/reindex_documents.py --force
    .\\.venv\\Scripts\\python.exe scripts/reindex_documents.py --document-id <uuid>

``--force`` rebuilds chunks even when a document already has some (useful after
changing RAG_CHUNK_SIZE, RAG_CHUNK_OVERLAP or EMBEDDING_MODEL).
"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

if hasattr(sys.stdout, "reconfigure"):
    # Windows consoles often use cp1252, which cannot print Thai filenames.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.core.config import settings  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import Document, DocumentChunk  # noqa: E402
from app.services import pdf_service, rag_service, storage_service  # noqa: E402
from sqlalchemy import func, select  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only list the documents that would be reindexed.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild chunks even for documents that already have them.",
    )
    parser.add_argument(
        "--document-id",
        action="append",
        default=[],
        help="Limit the run to a document UUID (repeatable).",
    )
    return parser.parse_args()


def _chunk_count(db, document_id: uuid.UUID) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
        )
        or 0
    )


def main() -> int:
    args = _parse_args()
    print(
        f"Embedding model: {settings.EMBEDDING_MODEL} "
        f"({settings.EMBEDDING_DIMENSION} dims), "
        f"chunk {settings.RAG_CHUNK_SIZE}/{settings.RAG_CHUNK_OVERLAP}"
    )

    selected = {uuid.UUID(value) for value in args.document_id}
    stats = {"indexed": 0, "skipped": 0, "failed": 0}

    with SessionLocal() as db:
        query = select(Document).where(Document.status == "completed")
        if selected:
            query = query.where(Document.id.in_(selected))
        documents = db.scalars(query.order_by(Document.created_at.asc())).all()

        print(f"Completed documents: {len(documents)}")

        for document in documents:
            existing = _chunk_count(db, document.id)
            needs_index = args.force or existing == 0

            if not needs_index:
                stats["skipped"] += 1
                print(f"  skip  {document.id}  chunks={existing}  {document.filename}")
                continue

            if args.dry_run:
                print(f"  plan  {document.id}  chunks={existing}  {document.filename}")
                continue

            try:
                pdf_bytes = storage_service.download_pdf_bytes(document.storage_key)
                extracted = pdf_service.extract_text(pdf_bytes)
                count = rag_service.index_document(
                    db,
                    document.id,
                    document.user_id,
                    extracted.pages,
                )
                stats["indexed"] += 1
                print(f"  ok    {document.id}  chunks={count}  {document.filename}")
            except Exception as exc:  # noqa: BLE001 - keep the batch running
                db.rollback()
                stats["failed"] += 1
                print(
                    f"  fail  {document.id}  {type(exc).__name__}: {exc}  {document.filename}",
                    file=sys.stderr,
                )

    print(f"Done: indexed={stats['indexed']} skipped={stats['skipped']} failed={stats['failed']}")
    return 1 if stats["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
