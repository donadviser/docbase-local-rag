"""
Base types shared across all extractors.

PageDict
    A single logical extraction unit — one page, one sheet, one slide, etc.
    All extractors return list[PageDict].

ExtractorFn
    The structural type every extractor must satisfy.
    Using a Protocol rather than an ABC keeps each extractor a plain function
    with no inheritance boilerplate.
"""

from pathlib import Path
from typing import Protocol, TypedDict


class PageDict(TypedDict):
    """One logical section extracted from a document."""

    text: str
    page: int  # 1-based; interpretation varies by format (page / sheet / slide)


class ExtractorFn(Protocol):
    """Callable signature every extractor must match."""

    def __call__(self, file_path: Path) -> list[PageDict]: ...


def single_page(text: str, page: int = 1) -> list[PageDict]:
    """Convenience helper: wrap a text block in a single-element list."""
    if not text.strip():
        return []
    return [PageDict(text=text, page=page)]
