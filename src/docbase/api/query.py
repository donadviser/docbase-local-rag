"""Query endpoint — retrieval + generation."""

from fastapi import APIRouter, HTTPException, Request

from docbase.config import settings
from docbase.core.embedder import get_embedding
from docbase.core.generator import build_context, generate
from docbase.core.store import VectorStore
from docbase.schemas.query import QueryRequest, QueryResponse, SourceRecord

router = APIRouter(prefix="/api", tags=["query"])


def _get_store(request: Request) -> VectorStore:
    return request.app.state.store  # type: ignore[no-any-return]


@router.post("/query", response_model=QueryResponse)
def query_documents(req: QueryRequest, request: Request) -> QueryResponse:
    store = _get_store(request)

    if store.count() == 0:
        raise HTTPException(status_code=400, detail="No documents indexed yet.")

    embed_model = req.embed_model or settings.default_embed

    # ── Embed the query ───────────────────────────────────────────────────────
    try:
        query_embedding = get_embedding(req.query, embed_model)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # ── Retrieve similar chunks ───────────────────────────────────────────────
    hits = store.query(query_embedding, top_k=req.top_k)
    if not hits:
        raise HTTPException(status_code=404, detail="No relevant chunks found.")

    # ── Detect embedding model mismatch ───────────────────────────────────────
    chunk_models = {h.metadata.get("embed_model", settings.default_embed) for h in hits}
    mismatched = chunk_models - {embed_model}
    warning: str | None = None
    if mismatched:
        quoted = ", ".join(f'"{m}"' for m in sorted(mismatched))
        warning = (
            f'Query embedded with "{embed_model}" but some retrieved chunks were '
            f"indexed with {quoted}. Similarity scores may be unreliable. "
            "Re-index affected documents with the current embedding model."
        )

    # ── Build context and generate ────────────────────────────────────────────
    context = build_context(
        docs=[h.document for h in hits],
        metas=[h.metadata for h in hits],
    )

    try:
        answer = generate(
            query=req.query,
            context=context,
            model=req.model or settings.default_llm,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # ── Assemble source records ───────────────────────────────────────────────
    sources = [
        SourceRecord(
            filename=h.metadata["filename"],
            file_type=h.metadata["file_type"],
            page=h.metadata["page"],
            chunk_index=h.metadata["chunk_index"],
            doc_id=h.metadata["doc_id"],
            uploaded_at=h.metadata["uploaded_at"],
            embed_model=h.metadata.get("embed_model", settings.default_embed),
            similarity_score=h.similarity,
            excerpt=h.document[:300] + ("..." if len(h.document) > 300 else ""),
        )
        for h in hits
    ]

    return QueryResponse(answer=answer, sources=sources, embed_model_warning=warning)
