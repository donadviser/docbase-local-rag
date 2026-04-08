"""Character-based chunking with configurable size and overlap."""


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """
    Split *text* into overlapping character windows.

    Parameters
    ----------
    text:
        The raw text to chunk.
    chunk_size:
        Maximum characters per chunk.
    chunk_overlap:
        How many characters the end of one chunk shares with the start of the next.
        Must be less than chunk_size.

    Returns
    -------
    list[str]
        Non-empty chunks in order.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be strictly less than chunk_size.")

    chunks: list[str] = []
    start = 0
    step = chunk_size - chunk_overlap

    while start < len(text):
        chunk = text[start : start + chunk_size]
        if chunk.strip():
            chunks.append(chunk)
        start += step

    return chunks
