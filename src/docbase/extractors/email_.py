import email as email_lib
from email import policy as email_policy
from pathlib import Path

from bs4 import BeautifulSoup

from docbase.extractors.base import PageDict, single_page

_EMAIL_HEADERS = ("From", "To", "Cc", "Subject", "Date")


def extract_eml(file_path: Path) -> list[PageDict]:
    msg = email_lib.message_from_bytes(
        file_path.read_bytes(),
        policy=email_policy.default,
    )
    parts: list[str] = []

    for header in _EMAIL_HEADERS:
        value = msg.get(header, "")
        if value:
            parts.append(f"{header}: {value}")

    for part in msg.walk():
        ct = part.get_content_type()
        if ct == "text/plain":
            parts.append(part.get_content())
        elif ct == "text/html":
            soup = BeautifulSoup(part.get_content(), "html.parser")
            parts.append(soup.get_text(separator="\n"))

    return single_page("\n\n".join(parts))


def extract_msg(file_path: Path) -> list[PageDict]:
    try:
        import extract_msg as extract_msg_lib
    except ImportError as exc:
        raise ValueError(
            "extract-msg is not installed. Run: uv add extract-msg"
        ) from exc

    msg = extract_msg_lib.Message(str(file_path))
    parts: list[str] = []

    for field in ("sender", "to", "cc", "subject", "date"):
        value = getattr(msg, field, None)
        if value:
            parts.append(f"{field.capitalize()}: {value}")

    body = msg.body or ""
    if body.strip():
        parts.append(body)

    msg.close()
    return single_page("\n\n".join(parts))
