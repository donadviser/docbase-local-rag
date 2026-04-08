"""Thin wrapper around the Ollama embedding API."""

import ollama


def get_embedding(text: str, model: str) -> list[float]:
    """
    Return the embedding vector for *text* using the given Ollama *model*.

    Raises
    ------
    RuntimeError
        If Ollama is unreachable or the model is not available locally.
    """
    try:
        response = ollama.embeddings(model=model, prompt=text)
        return response["embedding"]
    except Exception as exc:
        raise RuntimeError(
            f"Embedding failed with model '{model}': {exc}"
        ) from exc


def resolve_model_names(result: object) -> list[str]:
    """
    Normalise ``ollama.list()`` responses across library versions.

    Older versions return plain dicts; newer ones return typed objects.
    """
    raw: list[object]
    if isinstance(result, dict):
        raw = result.get("models", [])  # type: ignore[assignment]
    else:
        raw = getattr(result, "models", [])

    names: list[str] = []
    for m in raw:
        if isinstance(m, dict):
            name = m.get("name") or m.get("model", "")
        else:
            name = getattr(m, "name", None) or getattr(m, "model", "")
        if name:
            names.append(str(name))
    return names
