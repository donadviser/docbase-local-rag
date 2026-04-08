"""Pydantic schemas for the /api/query endpoint."""

from typing import Optional

from pydantic import BaseModel, Field

from docbase.config import settings


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language question.")
    top_k: int = Field(
        default=settings.default_top_k,
        ge=1,
        le=100,
        description="Number of chunks to retrieve.",
    )
    model: Optional[str] = Field(
        default=None,
        description="Ollama LLM model name. Defaults to settings.default_llm.",
    )
    embed_model: Optional[str] = Field(
        default=None,
        description="Ollama embedding model. Defaults to settings.default_embed.",
    )


class SourceRecord(BaseModel):
    filename: str
    file_type: str
    page: int
    chunk_index: int
    doc_id: str
    uploaded_at: str
    embed_model: str
    similarity_score: float
    excerpt: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceRecord]
    embed_model_warning: Optional[str] = None
