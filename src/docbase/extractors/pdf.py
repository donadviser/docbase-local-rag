from pathlib import Path

import pypdf

from docbase.extractors.base import PageDict


def extract(file_path: Path) -> list[PageDict]:
    reader = pypdf.PdfReader(str(file_path))
    pages: list[PageDict] = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(PageDict(text=text, page=i + 1))
    return pages
