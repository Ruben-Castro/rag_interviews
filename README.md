# RAG Document Assistant

The backend and frontend live in their respective folders. Docker Compose can build and run both services from the project root.

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f
```

Open the frontend at `http://localhost:8080` and the backend documentation at `http://localhost:8001/docs`.

Stop the services:

```bash
docker compose down
```

Before using background evaluations, apply all SQL migrations in
`backend/supabase/migrations/`. The Compose stack includes an
`evaluation-worker` service and mounts `data/golden_dataset.xlsx` into the API
and worker containers.

PDF uploads use the configured 1536-dimensional Pinecone index and populate V1,
V2, and V3 namespaces for both supported embedding models.

Evaluation runs always process the complete golden dataset against every selected
system. The details page groups results by question and shows the generated answer,
reference answer, retrieved context, and scores for each model individually.
Cited passages contain the complete retrieved chunk text and are highlighted in
the review. Evaluation controls include chunk size, overlap, RAG version, answer
models, and deletion of completed historical runs. V2 uses dense + BM25 hybrid
retrieval; V3 adds OpenAI reranking.

Each result snapshots all 13 XLSX golden-dataset fields and exposes an explicit
context outcome (`missing_required`, `retrieved_required`, `expected_none`, or
`retrieved_for_unanswerable`) so the UI does not infer answerability from prose.

The evaluator focuses on 1536-dimensional embeddings and exposes a separate model
selector for `text-embedding-3-small` and `text-embedding-3-large` across V1/V2/V3.

To use different host ports, copy the root `.env.example` to `.env` and edit `BACKEND_PORT` or `FRONTEND_PORT`. Provider credentials remain in `backend/.env`.
