"""Health and model discovery endpoints."""

from typing import Any

import ollama
from fastapi import APIRouter

from docbase.config import settings
from docbase.core.embedder import resolve_model_names

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health() -> dict[str, Any]:
    try:
        models = resolve_model_names(ollama.list())
        return {"status": "ok", "ollama_models": models}
    except Exception as exc:  # noqa: BLE001
        return {"status": "degraded", "error": str(exc)}


@router.get("/models")
def list_models() -> dict[str, Any]:
    """
    Return all locally available Ollama models and the configured defaults
    so the frontend can pre-select the correct option in each dropdown.
    """
    try:
        models = resolve_model_names(ollama.list())
        return {
            "models": models or [settings.default_llm],
            "default_llm": settings.default_llm,
            "default_embed": settings.default_embed,
        }
    except Exception:  # noqa: BLE001
        return {
            "models": [settings.default_llm],
            "default_llm": settings.default_llm,
            "default_embed": settings.default_embed,
        }
