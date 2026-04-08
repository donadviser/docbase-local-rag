"""
ChromaDB vector store wrapper.

``VectorStore`` owns the ChromaDB client and collection and exposes
only the operations the application actually needs, keeping the rest
of the codebase decoupled from the ChromaDB API.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import chromadb


@dataclass
class ChunkRecord:
    """Everything needed to persist a single chunk."""

    id: str
    embedding: list[float]
    document: str
    metadata: dict[str, Any]


@dataclass
class QueryHit:
    """A single result returned by a similarity search."""

    document: str
    metadata: dict[str, Any]
    distance: float

    @property
    def similarity(self) -> float:
        """Cosine similarity derived from cosine distance."""
        return round(1.0 - self.distance, 4)


@dataclass
class VectorStore:
    """
    Thin, testable wrapper around a single ChromaDB collection.

    Instantiated once during application lifespan and stored on
    ``app.state`` for injection into route handlers.
    """

    persist_dir: Path
    collection_name: str
    _client: chromadb.PersistentClient = field(init=False, repr=False)
    _collection: chromadb.Collection = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    # ── Write ─────────────────────────────────────────────────────────────────

    def add_chunks(self, chunks: list[ChunkRecord]) -> None:
        self._collection.add(
            ids=[c.id for c in chunks],
            embeddings=[c.embedding for c in chunks],
            documents=[c.document for c in chunks],
            metadatas=[c.metadata for c in chunks],
        )

    def delete_by_doc_id(self, doc_id: str) -> int:
        """Delete all chunks belonging to *doc_id*. Returns count deleted."""
        items = self._collection.get(where={"doc_id": doc_id})
        if not items["ids"]:
            return 0
        self._collection.delete(where={"doc_id": doc_id})
        return len(items["ids"])

    # ── Read ──────────────────────────────────────────────────────────────────

    def find_by_hash(self, file_hash: str) -> dict[str, Any] | None:
        """Return the first matching metadata dict, or None if not found."""
        result = self._collection.get(where={"file_hash": file_hash}, limit=1)
        if result["ids"]:
            return result["metadatas"][0] if result["metadatas"] else {}
        return None

    def doc_exists(self, doc_id: str) -> bool:
        result = self._collection.get(where={"doc_id": doc_id}, limit=1)
        return bool(result["ids"])

    def query(
        self,
        embedding: list[float],
        top_k: int,
    ) -> list[QueryHit]:
        n = min(top_k, self.count())
        if n == 0:
            return []
        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=n,
            include=["documents", "metadatas", "distances"],
        )
        return [
            QueryHit(document=doc, metadata=meta, distance=dist)
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        ]

    def all_metadata(self) -> list[dict[str, Any]]:
        return self._collection.get(include=["metadatas"])["metadatas"]

    def count(self) -> int:
        return self._collection.count()
