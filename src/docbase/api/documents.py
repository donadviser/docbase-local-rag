"""Document ingestion and management endpoints."""

import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from docbase.config import settings
from docbase.core.chunker import chunk_text
from docbase.core.embedder import get_embedding
from docbase.core.store import ChunkRecord, VectorStore
from docbase.extractors import SUPPORTED, extract_text
from docbase.schemas.documents import (
    DeleteResponse,
    DocumentRecord,
    UploadResponse,
)

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _get_store(request: Request) -> VectorStore:
    return request.app.state.store  # type: ignore[no-any-return]


@router.post("/upload")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    embed_model: str = Form(default=settings.default_embed),
) -> JSONResponse:
    store = _get_store(request)

    # ── Validate format ───────────────────────────────────────────────────────
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Supported: {', '.join(sorted(SUPPORTED))}",
        )

    # ── Deduplication — hash before any I/O ──────────────────────────────────
    raw = await file.read()
    file_hash = hashlib.md5(raw).hexdigest()

    existing = store.find_by_hash(file_hash)
    if existing is not None:
        return JSONResponse(
            status_code=200,
            content={
                "already_indexed": True,
                "filename": file.filename,
                "original_filename": existing.get("filename", "unknown"),
                "message": f'"{file.filename}" is already indexed and was skipped.',
            },
        )

    # ── Persist to disk ───────────────────────────────────────────────────────
    doc_id = str(uuid.uuid4())
    dest = settings.upload_dir / f"{doc_id}{suffix}"
    dest.write_bytes(raw)
    del raw  # release memory immediately

    # ── Extract text ──────────────────────────────────────────────────────────
    try:
        pages = extract_text(dest)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Text extraction failed: {exc}") from exc

    if not pages:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="No text could be extracted from this document.")

    # ── Chunk → embed → store ─────────────────────────────────────────────────
    uploaded_at = datetime.now(tz=timezone.utc).isoformat()
    file_size = dest.stat().st_size
    chunk_records: list[ChunkRecord] = []

    for page in pages:
        chunks = chunk_text(
            page["text"],
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        for chunk_idx, chunk in enumerate(chunks):
            try:
                embedding = get_embedding(chunk, embed_model)
            except RuntimeError as exc:
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=500, detail=str(exc)) from exc

            chunk_records.append(
                ChunkRecord(
                    id=f"{doc_id}_p{page['page']}_c{chunk_idx}",
                    embedding=embedding,
                    document=chunk,
                    metadata={
                        "doc_id": doc_id,
                        "filename": file.filename,
                        "file_type": suffix.lstrip("."),
                        "page": page["page"],
                        "chunk_index": chunk_idx,
                        "total_chunks": len(chunks),
                        "uploaded_at": uploaded_at,
                        "file_hash": file_hash,
                        "file_size_bytes": file_size,
                        "embed_model": embed_model,
                    },
                )
            )

    store.add_chunks(chunk_records)

    return JSONResponse(
        status_code=200,
        content=UploadResponse(
            doc_id=doc_id,
            filename=file.filename or "",
            pages=len(pages),
            chunks_indexed=len(chunk_records),
            uploaded_at=uploaded_at,
            embed_model=embed_model,
        ).model_dump(),
    )


@router.get("", response_model=list[DocumentRecord])
def list_documents(request: Request) -> list[DocumentRecord]:
    store = _get_store(request)
    all_meta = store.all_metadata()

    seen: dict[str, dict] = {}
    for meta in all_meta:
        doc_id = meta["doc_id"]
        if doc_id not in seen:
            seen[doc_id] = {
                "doc_id": doc_id,
                "filename": meta["filename"],
                "file_type": meta["file_type"],
                "uploaded_at": meta["uploaded_at"],
                "file_size_bytes": meta.get("file_size_bytes", 0),
                "embed_model": meta.get("embed_model", settings.default_embed),
                "chunk_count": 0,
                "pages": set(),
            }
        seen[doc_id]["chunk_count"] += 1
        seen[doc_id]["pages"].add(meta["page"])

    records: list[DocumentRecord] = []
    for doc in seen.values():
        records.append(
            DocumentRecord(
                doc_id=doc["doc_id"],
                filename=doc["filename"],
                file_type=doc["file_type"],
                uploaded_at=doc["uploaded_at"],
                file_size_bytes=doc["file_size_bytes"],
                embed_model=doc["embed_model"],
                chunk_count=doc["chunk_count"],
                page_count=len(doc["pages"]),
            )
        )

    records.sort(key=lambda r: r.uploaded_at, reverse=True)
    return records


@router.delete("/{doc_id}", response_model=DeleteResponse)
def delete_document(doc_id: str, request: Request) -> DeleteResponse:
    store = _get_store(request)

    if not store.doc_exists(doc_id):
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks_removed = store.delete_by_doc_id(doc_id)

    # Remove the original uploaded file if present
    for ext in SUPPORTED:
        candidate = settings.upload_dir / f"{doc_id}{ext}"
        if candidate.exists():
            candidate.unlink()
            break

    return DeleteResponse(deleted=doc_id, chunks_removed=chunks_removed)
