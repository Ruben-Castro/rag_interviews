# RAG Document Assistant 1.0

Production-style FastAPI backend for PDF ingestion, Pinecone retrieval, grounded answers, constrained document analysis, and Ragas evaluation. Controllers are thin; provider protocols keep Supabase, Pinecone, embeddings, chat, and evaluation replaceable in tests.

## Local setup

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
# Fill in the provider values in .env.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

OpenAPI is at `http://localhost:8000/docs`.

Settings are loaded from `backend/.env`. Health works without credentials;
provider-backed endpoints return HTTP 503 until Supabase, Pinecone, and the LLM
provider are configured.

## Infrastructure

Run `supabase/migrations/001_initial_schema.sql` in the Supabase SQL editor, then create a private Storage bucket named `documents`. Keep the service-role key backend-only.

For background, multi-system evaluations also run
`supabase/migrations/002_background_evaluations.sql` and
`supabase/migrations/003_golden_dataset_metadata.sql`. Docker Compose mounts the
root `data/` directory read-only and starts `evaluation-worker`, which processes
pending benchmark runs.

Create one Pinecone index using cosine similarity and `EMBEDDING_DIMENSION`; set its name and preferably its host in `.env`. A dimension mismatch requires recreating the index or selecting a matching embedding model.

The active comparison dimension is 1536. Configure its cosine Pinecone index in
`PINECONE_INDEX_HOSTS`. V1, V2, and V3 use separate namespaces, and each version
has namespaces for both supported embedding models.

Retrieval versions are intentionally distinct:

- V1 uses dense semantic vector search.
- V2 fuses dense search with an in-process BM25 lexical ranking.
- V3 reranks a larger V2 hybrid candidate set with the selected OpenAI answer model.

All versions use 1536-dimensional vectors. Evaluations independently select either
`text-embedding-3-small` or `text-embedding-3-large`. Upload embeds once per model
and writes those vectors to all three version-specific namespaces.

Evaluations can override chunk size and overlap. Custom chunk variants are rebuilt
from the raw Supabase chunk text and written to isolated Pinecone namespaces such
as `rag-v2-small-768-c600-o100`.

When using the OpenAI API, use an embeddings endpoint model such as
`text-embedding-3-small`; sentence-transformer model IDs are not valid OpenAI
embedding model IDs. The application passes `EMBEDDING_DIMENSION` to OpenAI's
v3 embeddings API so it can match the Pinecone index dimension.

## Commands

```bash
pytest
pytest --cov=app.services --cov-report=term-missing
ruff format .
ruff check .
mypy app
python -m app.scripts.ingest_directory --path ./data/pdfs
docker build -t rag-document-assistant .
```

## Examples

```bash
curl -F 'file=@manual.pdf;type=application/pdf' -F 'title=Maintenance manual' http://localhost:8000/api/v1/documents/upload
curl http://localhost:8000/api/v1/documents?page=1\&page_size=20
curl -H 'Content-Type: application/json' -d '{"question":"What inspection interval is required?","top_k":5}' http://localhost:8000/api/v1/rag/query
curl -H 'Content-Type: application/json' -d '{"question":"Compare the manuals","max_steps":3}' http://localhost:8000/api/v1/agents/document-analyst
curl -H 'Content-Type: application/json' -d '{"name":"All systems","rag_system_ids":["v1-large-1536","v2-large-1536","v3-large-1536"],"chat_models":["gpt-4o-mini"],"chunk_size_tokens":600,"chunk_overlap_tokens":100,"top_k":5}' http://localhost:8000/api/v1/evaluations/run
```

## API

- `GET /api/v1/health`
- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`, `GET /api/v1/documents/{id}`
- `POST /api/v1/documents/{id}/reingest`, `DELETE /api/v1/documents/{id}`
- `POST /api/v1/rag/query`
- `POST /api/v1/agents/document-analyst`
- `POST /api/v1/evaluations/run`, `GET /api/v1/evaluations`, `GET /api/v1/evaluations/{id}`, `DELETE /api/v1/evaluations/{id}`

Every evaluation run uses all 13 fields from the mounted XLSX golden dataset.
Results are stored separately for every question and selected RAG
system and answer model; manual evaluation samples are not accepted by the v1 UI.
RAG answers are generated concurrently, evaluation query-history writes are
skipped, and Ragas scores the complete dataset in configurable batches.

Scanned/image-only PDFs return a clear error because OCR is intentionally outside v1. Provider integration tests should be marked `integration` and run only with explicit credentials.
