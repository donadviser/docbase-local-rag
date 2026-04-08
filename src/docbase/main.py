"""
Application entry point.

Exports
-------
app
    The FastAPI instance — used by uvicorn:
        uv run uvicorn docbase.main:app --reload

run()
    Called by the ``docbase`` CLI script defined in pyproject.toml:
        uv run docbase
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from docbase.api import health, documents, query
from docbase.config import settings
from docbase.core.store import VectorStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Create long-lived resources on startup, clean up on shutdown.

    The VectorStore is attached to ``app.state`` so every request handler
    can access it via ``request.app.state.store`` without a global variable
    or a dependency that re-opens the database on every call.
    """
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)

    app.state.store = VectorStore(
        persist_dir=settings.chroma_dir,
        collection_name=settings.collection_name,
    )

    yield  # application runs here

    # ChromaDB PersistentClient has no explicit close — nothing to tear down.


def create_app() -> FastAPI:
    """
    App factory.

    Keeping creation in a function (rather than at module level) makes the
    app trivially importable in tests without side-effects.
    """
    app = FastAPI(
        title="Docbase — Local RAG API",
        description="Privacy-preserving RAG system for intelligent document processing.",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── API routers ───────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(documents.router)
    app.include_router(query.router)

    # ── Static frontend — must be last (catch-all route) ─────────────────────
    app.mount(
        "/",
        StaticFiles(directory=str(settings.static_dir), html=True),
        name="static",
    )

    return app


app = create_app()


def run() -> None:
    """Entry point for the ``docbase`` CLI script."""
    uvicorn.run(
        "docbase.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
    )
