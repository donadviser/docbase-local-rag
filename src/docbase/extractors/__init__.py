"""
Extractor registry.

Adding support for a new file format is a two-step operation:
  1. Create a module in this package with an ``extract(path) -> list[PageDict]`` function.
  2. Register it here: REGISTRY[".ext"] = your_module.extract

Nothing else needs to change.
"""

from pathlib import Path

from docbase.extractors.base import ExtractorFn, PageDict
from docbase.extractors import (
    email_,
    markup,
    pdf,
    presentation,
    spreadsheet,
    word,
)

REGISTRY: dict[str, ExtractorFn] = {
    # Documents
    ".pdf":  pdf.extract,
    ".docx": word.extract,
    ".doc":  word.extract,
    # Spreadsheets
    ".xlsx": spreadsheet.extract_xlsx,
    ".xls":  spreadsheet.extract_xls,
    ".csv":  spreadsheet.extract_csv,
    ".tsv":  spreadsheet.extract_tsv,
    # Presentations
    ".pptx": presentation.extract_pptx,
    ".ppt":  presentation.extract_ppt,
    # Email
    ".eml":  email_.extract_eml,
    ".msg":  email_.extract_msg,
    # Web & Markup
    ".html": markup.extract_html,
    ".htm":  markup.extract_html,
    ".md":   markup.extract_markdown,
    ".txt":  markup.extract_txt,
}

SUPPORTED: frozenset[str] = frozenset(REGISTRY)


def extract_text(file_path: Path) -> list[PageDict]:
    """
    Dispatch to the correct extractor based on file suffix.

    Raises
    ------
    ValueError
        If the suffix is not in REGISTRY.
    """
    suffix = file_path.suffix.lower()
    extractor = REGISTRY.get(suffix)
    if extractor is None:
        raise ValueError(
            f"Unsupported file type: '{suffix}'. "
            f"Supported: {', '.join(sorted(SUPPORTED))}"
        )
    return extractor(file_path)
