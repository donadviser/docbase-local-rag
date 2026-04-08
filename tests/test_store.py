"""
VectorStore unit tests.

Uses a real ChromaDB PersistentClient pointed at pytest's tmp_path,
so tests are self-contained and leave no side-effects on the actual store.
All embeddings are dummy fixed-length vectors (dim=4) so no Ollama
connection is required.
"""

from pathlib import Path

import pytest

from docbase.core.store import ChunkRecord, VectorStore


_DIM = 4  # tiny dummy embedding dimension


def _vec(val: float) -> list[float]:
    return [val] * _DIM


def _store(tmp_path: Path) -> VectorStore:
    return VectorStore(persist_dir=tmp_path / "chroma", collection_name="test")


def _chunk(
    doc_id: str = "doc1",
    chunk_id: str = "doc1_p1_c0",
    text: str = "sample text",
    val: float = 0.5,
    embed_model: str = "nomic-embed-text",
) -> ChunkRecord:
    return ChunkRecord(
        id=chunk_id,
        embedding=_vec(val),
        document=text,
        metadata={
            "doc_id": doc_id,
            "filename": f"{doc_id}.txt",
            "file_type": "txt",
            "page": 1,
            "chunk_index": 0,
            "total_chunks": 1,
            "uploaded_at": "2025-01-01T00:00:00+00:00",
            "file_hash": f"hash_{doc_id}",
            "file_size_bytes": 100,
            "embed_model": embed_model,
        },
    )


# ── Basic operations ──────────────────────────────────────────────────────────

def test_empty_store_count_is_zero(tmp_path: Path) -> None:
    store = _store(tmp_path)
    assert store.count() == 0


def test_add_chunk_increments_count(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk()])
    assert store.count() == 1


def test_add_multiple_chunks(tmp_path: Path) -> None:
    store = _store(tmp_path)
    chunks = [
        _chunk(chunk_id="doc1_p1_c0", text="first chunk"),
        _chunk(chunk_id="doc1_p1_c1", text="second chunk"),
    ]
    store.add_chunks(chunks)
    assert store.count() == 2


# ── Deduplication ─────────────────────────────────────────────────────────────

def test_find_by_hash_returns_none_when_absent(tmp_path: Path) -> None:
    store = _store(tmp_path)
    assert store.find_by_hash("nonexistent") is None


def test_find_by_hash_returns_metadata_when_present(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk(doc_id="doc1")])
    result = store.find_by_hash("hash_doc1")
    assert result is not None
    assert result["filename"] == "doc1.txt"


# ── Existence check ───────────────────────────────────────────────────────────

def test_doc_exists_false_when_absent(tmp_path: Path) -> None:
    store = _store(tmp_path)
    assert store.doc_exists("missing_doc") is False


def test_doc_exists_true_after_add(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk(doc_id="docX")])
    assert store.doc_exists("docX") is True


# ── Deletion ──────────────────────────────────────────────────────────────────

def test_delete_removes_chunks(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([
        _chunk(doc_id="a", chunk_id="a_p1_c0"),
        _chunk(doc_id="a", chunk_id="a_p1_c1", text="second"),
    ])
    removed = store.delete_by_doc_id("a")
    assert removed == 2
    assert store.count() == 0


def test_delete_only_removes_target_doc(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk(doc_id="keep", chunk_id="keep_p1_c0")])
    store.add_chunks([_chunk(doc_id="remove", chunk_id="remove_p1_c0")])
    store.delete_by_doc_id("remove")
    assert store.count() == 1
    assert store.doc_exists("keep")


def test_delete_nonexistent_doc_returns_zero(tmp_path: Path) -> None:
    store = _store(tmp_path)
    assert store.delete_by_doc_id("ghost") == 0


# ── Query ─────────────────────────────────────────────────────────────────────

def test_query_returns_hits(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk(val=1.0)])
    hits = store.query(embedding=_vec(1.0), top_k=5)
    assert len(hits) == 1


def test_query_respects_top_k(tmp_path: Path) -> None:
    store = _store(tmp_path)
    chunks = [
        _chunk(chunk_id=f"doc1_p1_c{i}", text=f"chunk {i}", val=float(i) / 10)
        for i in range(5)
    ]
    store.add_chunks(chunks)
    hits = store.query(embedding=_vec(0.5), top_k=2)
    assert len(hits) == 2


def test_query_hit_has_similarity_in_range(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk(val=0.8)])
    hits = store.query(embedding=_vec(0.8), top_k=1)
    assert 0.0 <= hits[0].similarity <= 1.0


def test_query_on_empty_store_returns_empty(tmp_path: Path) -> None:
    store = _store(tmp_path)
    hits = store.query(embedding=_vec(0.5), top_k=5)
    assert hits == []


# ── all_metadata ──────────────────────────────────────────────────────────────

def test_all_metadata_reflects_added_chunks(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_chunks([_chunk(doc_id="meta_test")])
    metas = store.all_metadata()
    assert any(m["doc_id"] == "meta_test" for m in metas)
