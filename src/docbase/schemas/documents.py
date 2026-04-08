"""Pydantic schemas for the /api/documents endpoints."""

from pydantic import BaseModel


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    pages: int
    chunks_indexed: int
    uploaded_at: str
    embed_model: str


class AlreadyIndexedResponse(BaseModel):
    already_indexed: bool = True
    filename: str
    original_filename: str
    message: str


class DocumentRecord(BaseModel):
    doc_id: str
    filename: str
    file_type: str
    uploaded_at: str
    file_size_bytes: int
    embed_model: str
    chunk_count: int
    page_count: int


class DeleteResponse(BaseModel):
    deleted: str
    chunks_removed: int
