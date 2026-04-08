import csv
import io
from pathlib import Path

import openpyxl
import xlrd

from docbase.extractors.base import PageDict, single_page


def extract_xlsx(file_path: Path) -> list[PageDict]:
    wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
    pages: list[PageDict] = []
    for sheet_idx, sheet in enumerate(wb.worksheets, 1):
        rows: list[str] = []
        for row in sheet.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None and str(c).strip()]
            if cells:
                rows.append(" | ".join(cells))
        if rows:
            pages.append(PageDict(
                text=f"[Sheet: {sheet.title}]\n" + "\n".join(rows),
                page=sheet_idx,
            ))
    wb.close()
    return pages


def extract_xls(file_path: Path) -> list[PageDict]:
    wb = xlrd.open_workbook(str(file_path))
    pages: list[PageDict] = []
    for sheet_idx in range(wb.nsheets):
        sheet = wb.sheet_by_index(sheet_idx)
        rows: list[str] = []
        for r in range(sheet.nrows):
            cells = [
                str(sheet.cell_value(r, c))
                for c in range(sheet.ncols)
                if str(sheet.cell_value(r, c)).strip()
            ]
            if cells:
                rows.append(" | ".join(cells))
        if rows:
            pages.append(PageDict(
                text=f"[Sheet: {sheet.name}]\n" + "\n".join(rows),
                page=sheet_idx + 1,
            ))
    return pages


def _delimited(file_path: Path, delimiter: str) -> list[PageDict]:
    raw = file_path.read_text(encoding="utf-8", errors="ignore")
    rows = [
        " | ".join(r)
        for r in csv.reader(io.StringIO(raw), delimiter=delimiter)
        if any(c.strip() for c in r)
    ]
    return single_page("\n".join(rows))


def extract_csv(file_path: Path) -> list[PageDict]:
    return _delimited(file_path, ",")


def extract_tsv(file_path: Path) -> list[PageDict]:
    return _delimited(file_path, "\t")
