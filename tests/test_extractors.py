"""
Extractor tests — exercises the registry dispatcher and individual parsers
using files written to pytest's tmp_path fixture. No real documents required.
"""

import csv
from pathlib import Path

import pytest

from docbase.extractors import SUPPORTED, extract_text
from docbase.extractors.base import PageDict


# ── Helpers ───────────────────────────────────────────────────────────────────

def _text(pages: list[PageDict]) -> str:
    return "\n".join(p["text"] for p in pages)


# ── Registry ──────────────────────────────────────────────────────────────────

def test_supported_set_is_non_empty() -> None:
    assert len(SUPPORTED) > 0


def test_all_supported_have_dot_prefix() -> None:
    for ext in SUPPORTED:
        assert ext.startswith("."), f"Extension '{ext}' is missing leading dot"


def test_unsupported_extension_raises_value_error(tmp_path: Path) -> None:
    fake = tmp_path / "file.xyz"
    fake.write_text("content")
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text(fake)


# ── Plain text ────────────────────────────────────────────────────────────────

def test_txt_extraction(tmp_path: Path) -> None:
    content = "Hello from a text file.\nSecond line."
    f = tmp_path / "sample.txt"
    f.write_text(content, encoding="utf-8")
    pages = extract_text(f)
    assert len(pages) == 1
    assert pages[0]["page"] == 1
    assert "Hello from a text file" in pages[0]["text"]


def test_txt_empty_file_returns_empty(tmp_path: Path) -> None:
    f = tmp_path / "empty.txt"
    f.write_text("   \n\t  ", encoding="utf-8")
    assert extract_text(f) == []


# ── CSV ───────────────────────────────────────────────────────────────────────

def test_csv_extraction(tmp_path: Path) -> None:
    f = tmp_path / "data.csv"
    f.write_text("name,age\nAlice,30\nBob,25\n", encoding="utf-8")
    pages = extract_text(f)
    text = _text(pages)
    assert "Alice" in text
    assert "Bob" in text
    assert "|" in text  # cells are pipe-joined


def test_csv_empty_rows_excluded(tmp_path: Path) -> None:
    f = tmp_path / "sparse.csv"
    f.write_text("a,b\n,\nc,d\n", encoding="utf-8")
    pages = extract_text(f)
    text = _text(pages)
    assert "c" in text
    # The all-empty row should not appear as a standalone pipe
    assert "\n|\n" not in text


# ── TSV ───────────────────────────────────────────────────────────────────────

def test_tsv_extraction(tmp_path: Path) -> None:
    f = tmp_path / "data.tsv"
    f.write_text("col1\tcol2\nfoo\tbar\n", encoding="utf-8")
    pages = extract_text(f)
    text = _text(pages)
    assert "foo" in text
    assert "bar" in text


# ── Markdown ──────────────────────────────────────────────────────────────────

def test_markdown_extraction(tmp_path: Path) -> None:
    f = tmp_path / "doc.md"
    f.write_text("# Title\n\nSome **bold** text and a list:\n\n- item one\n- item two\n", encoding="utf-8")
    pages = extract_text(f)
    text = _text(pages)
    assert "Title" in text
    assert "item one" in text
    assert "item two" in text
    # Markdown markup should be stripped
    assert "**" not in text
    assert "#" not in text


# ── HTML ──────────────────────────────────────────────────────────────────────

def test_html_extraction(tmp_path: Path) -> None:
    f = tmp_path / "page.html"
    f.write_text(
        "<html><head><title>T</title></head><body>"
        "<p>Main content</p>"
        "<script>alert('x')</script>"
        "</body></html>",
        encoding="utf-8",
    )
    pages = extract_text(f)
    text = _text(pages)
    assert "Main content" in text
    assert "alert" not in text  # script tag stripped


def test_htm_extension_works(tmp_path: Path) -> None:
    f = tmp_path / "page.htm"
    f.write_text("<body><p>HTM file</p></body>", encoding="utf-8")
    pages = extract_text(f)
    assert "HTM file" in _text(pages)


# ── Page numbering ────────────────────────────────────────────────────────────

def test_pages_are_one_indexed(tmp_path: Path) -> None:
    f = tmp_path / "sample.txt"
    f.write_text("content", encoding="utf-8")
    pages = extract_text(f)
    assert all(p["page"] >= 1 for p in pages)


# ── PageDict structure ────────────────────────────────────────────────────────

def test_page_dicts_have_required_keys(tmp_path: Path) -> None:
    f = tmp_path / "check.txt"
    f.write_text("checking keys", encoding="utf-8")
    pages = extract_text(f)
    for page in pages:
        assert "text" in page
        assert "page" in page
        assert isinstance(page["text"], str)
        assert isinstance(page["page"], int)
