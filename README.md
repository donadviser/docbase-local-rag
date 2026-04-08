# Docbase — Local RAG for Intelligent Document Processing

A fully local, privacy-preserving Retrieval-Augmented Generation (RAG) system for intelligent document processing. Built with FastAPI, ChromaDB, and Ollama, it ingests documents across fourteen file formats, chunks and embeds them into a persistent vector store, and answers natural language queries with full source attribution — all running on your own machine with no data leaving your environment.

---

## Project Structure

```
docbase/
├── pyproject.toml              # Project definition, dependencies, tool config
├── .python-version             # Pinned Python version for uv
├── .env.example                # All available environment variables
├── static/
│   └── index.html              # Single-file frontend
├── src/
│   └── docbase/
│       ├── __init__.py
│       ├── main.py             # App factory + lifespan + CLI entry point
│       ├── config.py           # Pydantic-settings — env-var driven config
│       ├── api/
│       │   ├── health.py       # GET /api/health, GET /api/models
│       │   ├── documents.py    # POST/GET/DELETE /api/documents
│       │   └── query.py        # POST /api/query
│       ├── core/
│       │   ├── chunker.py      # chunk_text()
│       │   ├── embedder.py     # get_embedding(), resolve_model_names()
│       │   ├── generator.py    # build_context(), generate()
│       │   └── store.py        # VectorStore, ChunkRecord, QueryHit
│       ├── extractors/
│       │   ├── __init__.py     # REGISTRY, SUPPORTED, extract_text() dispatcher
│       │   ├── base.py         # PageDict TypedDict, ExtractorFn Protocol
│       │   ├── pdf.py
│       │   ├── word.py
│       │   ├── spreadsheet.py
│       │   ├── presentation.py
│       │   ├── email_.py
│       │   └── markup.py
│       └── schemas/
│           ├── documents.py    # Upload, list, delete schemas
│           └── query.py        # QueryRequest, QueryResponse, SourceRecord
└── tests/
    ├── test_chunker.py
    ├── test_extractors.py
    └── test_store.py
```

---

## Setup

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) — `curl -LsSf https://astral.sh/uv/install.sh | sh`
- [Ollama](https://ollama.com) installed and running

### 1. Pull required Ollama models

```bash
ollama pull nomic-embed-text   # embedding model — required
ollama pull llama3.2           # default LLM — or any alternative
```

### 2. Clone and install

```bash
git clone https://github.com/<your-username>/docbase.git
cd docbase
uv sync                        # creates .venv and installs all deps from pyproject.toml
```

### 3. Configure (optional)

```bash
cp .env.example .env
# Edit .env to change defaults — all variables are optional
```

### 4. Run

```bash
# Via the CLI entry point
uv run docbase

# Or directly with uvicorn
uv run uvicorn docbase.main:app --reload --port 8000
```

Open `http://localhost:8000`.

---

## Development Workflow

```bash
# Run tests
uv run pytest

# Lint
uv run ruff check src tests

# Format
uv run ruff format src tests

# Type-check
uv run mypy src

# Add a production dependency
uv add httpx

# Add a dev-only dependency
uv add --dev pytest-cov

# Upgrade all deps
uv sync --upgrade
```

---

## Configuration

Every value in `config.py` can be set via a `DOCBASE_`-prefixed environment variable or in a `.env` file. No source code changes required.

| Variable | Default | Description |
|---|---|---|
| `DOCBASE_DEFAULT_EMBED` | `nomic-embed-text` | Default Ollama embedding model |
| `DOCBASE_DEFAULT_LLM` | `llama3.2` | Default Ollama generation model |
| `DOCBASE_CHUNK_SIZE` | `1200` | Characters per chunk |
| `DOCBASE_CHUNK_OVERLAP` | `200` | Overlap between adjacent chunks |
| `DOCBASE_DEFAULT_TOP_K` | `15` | Chunks retrieved per query |
| `DOCBASE_UPLOAD_DIR` | `uploads` | Where original files are stored |
| `DOCBASE_CHROMA_DIR` | `docs_store` | ChromaDB persistence directory |
| `DOCBASE_PORT` | `8000` | Server port |
| `DOCBASE_RELOAD` | `false` | Enable uvicorn auto-reload |

Both the embedding model and the LLM model can also be changed per-request from the UI dropdowns without restarting the server.

---

## Supported File Formats

| Category | Formats |
|---|---|
| Documents | `.pdf`, `.docx`, `.doc` |
| Spreadsheets | `.xlsx`, `.xls`, `.csv`, `.tsv` |
| Presentations | `.pptx` |
| Email | `.eml`, `.msg` |
| Web and Markup | `.html`, `.htm`, `.md`, `.txt` |

### Adding a new format

1. Create `src/docbase/extractors/myformat.py` with an `extract(path: Path) -> list[PageDict]` function.
2. Register it in `src/docbase/extractors/__init__.py`:
   ```python
   REGISTRY[".myext"] = myformat.extract
   ```

Nothing else needs to change.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Ollama connectivity and available models |
| `GET` | `/api/models` | Locally available Ollama models and configured defaults |
| `POST` | `/api/documents/upload` | Upload and index a document |
| `GET` | `/api/documents` | List all indexed documents with metadata |
| `DELETE` | `/api/documents/{doc_id}` | Remove a document and all its chunks |
| `POST` | `/api/query` | Query the document corpus |

### Query request body

```json
{
  "query": "What are the key risks?",
  "top_k": 15,
  "model": "llama3.2",
  "embed_model": "nomic-embed-text"
}
```

---

## Key Design Decisions

**App factory pattern** — `create_app()` returns the FastAPI instance rather than constructing it at module level. This makes the application importable in tests without side-effects, and allows multiple instances to be created with different configurations.

**Lifespan for shared resources** — The `VectorStore` is created once in the lifespan context manager and stored on `app.state`. Route handlers access it via `request.app.state.store`, avoiding global variables and per-request database connections.

**Extractor registry** — `REGISTRY` is a plain dict mapping file extensions to callable extractors. Adding a format is two lines. The dispatcher (`extract_text`) is a single function that knows nothing about individual formats.

**`VectorStore` as a typed wrapper** — The ChromaDB client is encapsulated behind a dataclass with a typed interface. The rest of the application never imports `chromadb` directly, making it straightforward to swap the vector database without touching any route code.

**`pydantic-settings` for config** — All tuneable values live in one `Settings` class. Environment variables, `.env` files, and defaults are all handled by the library. There are no scattered `os.getenv()` calls.

**No global mutable state** — Configuration is a module-level singleton (read-only after import). The vector store is on `app.state`. Embedding and generation functions are stateless.

---

## Resetting the Index

```bash
rm -rf docs_store/ uploads/
```

---

## Licence

MIT
