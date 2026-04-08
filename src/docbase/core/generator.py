"""LLM generation via Ollama chat."""

import ollama

_SYSTEM_PROMPT = """\
You are a precise document assistant. Your job is to extract and present \
information completely and accurately from the context provided.

STRICT RULES:
- Answer using ONLY the context below — do not add outside knowledge.
- If the question asks for a list, enumerate EVERY item present in the context. \
Do not summarise, truncate, or say "and more" — include all of them.
- If the same information appears in multiple sources, merge it into one complete \
list without duplicates.
- If the answer is genuinely not in the context, say so clearly.
- Always cite which source(s) each piece of information comes from.\
"""


def build_context(docs: list[str], metas: list[dict]) -> str:  # type: ignore[type-arg]
    """Concatenate retrieved chunks into a numbered source block."""
    parts = [
        f"[Source {i + 1}: {m['filename']}, page {m['page']}]\n{d}"
        for i, (d, m) in enumerate(zip(docs, metas))
    ]
    return "\n\n---\n\n".join(parts)


def generate(query: str, context: str, model: str) -> str:
    """
    Run a RAG-style chat completion via Ollama.

    Raises
    ------
    RuntimeError
        If Ollama is unreachable or the model is not available locally.
    """
    prompt = (
        f"{_SYSTEM_PROMPT}\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n\n"
        "Answer (be exhaustive and complete — do not omit any items):"
    )
    try:
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response["message"]["content"]
    except Exception as exc:
        raise RuntimeError(
            f"LLM generation failed with model '{model}': {exc}"
        ) from exc
