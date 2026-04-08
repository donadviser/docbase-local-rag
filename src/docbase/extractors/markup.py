from pathlib import Path

import markdown as md_lib
from bs4 import BeautifulSoup

from docbase.extractors.base import PageDict, single_page

_NOISE_TAGS = ["script", "style", "noscript", "head"]


def _read(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8", errors="ignore")


def extract_html(file_path: Path) -> list[PageDict]:
    soup = BeautifulSoup(_read(file_path), "html.parser")
    for tag in soup(_NOISE_TAGS):
        tag.decompose()
    lines = [
        line.strip()
        for line in soup.get_text(separator="\n").splitlines()
        if line.strip()
    ]
    return single_page("\n".join(lines))


def extract_markdown(file_path: Path) -> list[PageDict]:
    html = md_lib.markdown(_read(file_path))
    text = BeautifulSoup(html, "html.parser").get_text(separator="\n")
    return single_page(text)


def extract_txt(file_path: Path) -> list[PageDict]:
    return single_page(_read(file_path))
