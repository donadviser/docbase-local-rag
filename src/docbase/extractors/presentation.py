from pathlib import Path

from pptx import Presentation

from docbase.extractors.base import PageDict


def extract_pptx(file_path: Path) -> list[PageDict]:
    prs = Presentation(str(file_path))
    pages: list[PageDict] = []

    for slide_idx, slide in enumerate(prs.slides, 1):
        parts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    t = para.text.strip()
                    if t:
                        parts.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    row_text = " | ".join(
                        c.text.strip() for c in row.cells if c.text.strip()
                    )
                    if row_text:
                        parts.append(row_text)
        if parts:
            pages.append(PageDict(
                text=f"[Slide {slide_idx}]\n" + "\n".join(parts),
                page=slide_idx,
            ))

    return pages


def extract_ppt(file_path: Path) -> list[PageDict]:  # noqa: ARG001
    raise ValueError(
        ".ppt (PowerPoint 97-2003) cannot be parsed directly. "
        "Open in LibreOffice or PowerPoint and save as .pptx, then re-upload."
    )
