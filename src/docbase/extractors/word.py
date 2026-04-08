from pathlib import Path

import docx as python_docx

from docbase.extractors.base import PageDict, single_page


def extract(file_path: Path) -> list[PageDict]:
    doc = python_docx.Document(str(file_path))

    lines: list[str] = [p.text for p in doc.paragraphs if p.text.strip()]

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
            if row_text:
                lines.append(row_text)

    return single_page("\n".join(lines))
