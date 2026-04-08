"""Unit tests for the chunker — no external dependencies required."""

import pytest

from docbase.core.chunker import chunk_text


def test_single_chunk_when_text_fits() -> None:
    text = "Hello world"
    result = chunk_text(text, chunk_size=100, chunk_overlap=10)
    assert result == [text]


def test_splits_into_multiple_chunks() -> None:
    # 50-char text, chunk_size=20, overlap=5 → step=15
    text = "A" * 50
    result = chunk_text(text, chunk_size=20, chunk_overlap=5)
    assert len(result) > 1
    for chunk in result:
        assert len(chunk) <= 20


def test_overlap_shared_content() -> None:
    text = "0123456789"  # 10 chars
    # chunk_size=6, overlap=2 → step=4
    # chunk 0: [0:6] = "012345"
    # chunk 1: [4:10] = "456789"
    result = chunk_text(text, chunk_size=6, chunk_overlap=2)
    assert result[0][-2:] == result[1][:2], "overlap region must be shared"


def test_empty_chunks_are_excluded() -> None:
    # Whitespace-only chunk should be filtered out
    text = "Hello" + "   " * 200 + "World"
    result = chunk_text(text, chunk_size=10, chunk_overlap=2)
    for chunk in result:
        assert chunk.strip(), "no whitespace-only chunks expected"


def test_empty_string_returns_empty_list() -> None:
    assert chunk_text("", chunk_size=100, chunk_overlap=10) == []


def test_whitespace_only_returns_empty_list() -> None:
    assert chunk_text("   \n\t  ", chunk_size=100, chunk_overlap=10) == []


def test_invalid_overlap_raises() -> None:
    with pytest.raises(ValueError, match="chunk_overlap must be strictly less than chunk_size"):
        chunk_text("some text", chunk_size=10, chunk_overlap=10)


def test_exact_chunk_size_boundary() -> None:
    text = "X" * 100
    result = chunk_text(text, chunk_size=100, chunk_overlap=0)
    assert result == [text]


def test_returns_list_of_strings() -> None:
    result = chunk_text("abc def ghi", chunk_size=5, chunk_overlap=1)
    assert all(isinstance(c, str) for c in result)
