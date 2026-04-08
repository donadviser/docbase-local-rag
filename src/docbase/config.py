"""
Application configuration.

All values can be overridden via environment variables (case-insensitive).
Example:
    DOCBASE_DEFAULT_LLM=mistral uvicorn docbase.main:app
    DOCBASE_CHUNK_SIZE=1500 uv run docbase
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DOCBASE_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Directories ───────────────────────────────────────────────────────────
    upload_dir: Path = Path("uploads")
    chroma_dir: Path = Path("docs_store")
    static_dir: Path = Path("static")

    # ── ChromaDB ─────────────────────────────────────────────────────────────
    collection_name: str = "local_rag_docs"

    # ── Ollama defaults ───────────────────────────────────────────────────────
    default_embed: str = "nomic-embed-text"
    default_llm: str = "llama3.2"

    # ── Chunking ──────────────────────────────────────────────────────────────
    chunk_size: int = 1200
    chunk_overlap: int = 200

    # ── Retrieval ─────────────────────────────────────────────────────────────
    default_top_k: int = 15

    # ── API ───────────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False


# Module-level singleton — import this everywhere rather than constructing Settings()
settings = Settings()
