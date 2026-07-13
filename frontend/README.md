# RAG Document Assistant Frontend

React 19 + TypeScript frontend for the FastAPI document assistant.

## Setup

Prerequisites: Node.js 20.14+ and the backend running on port 8000.

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

`VITE_API_BASE_URL` controls the backend URL and defaults in `.env.example` to `http://localhost:8000/api/v1`. Never place Supabase, Pinecone, or model credentials in frontend environment variables.

## Quality and build

```bash
npm run format
npm run lint
npm run typecheck
npm run test
npm run test:coverage
npm run build
npm run preview
docker build -t rag-frontend .
docker run -p 8080:80 rag-frontend
```

Pages include Dashboard, Documents, Ask Documents, Document Agent, Evaluations, and evaluation details. If requests fail, confirm the backend is running, CORS includes `http://localhost:5173`, and `VITE_API_BASE_URL` includes `/api/v1`.
