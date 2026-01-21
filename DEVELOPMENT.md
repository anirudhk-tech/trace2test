# Development (Week 1 MVP)

This repo is a monorepo with:

- `apps/local-api`: FastAPI ingestion API + SQLite storage
- `apps/dashboard`: Next.js dashboard
- `packages/trace-schema`: shared JSON schema + fixtures
- `packages/sdk-python`: Python instrumentation (OpenAI)
- `packages/sdk-ts`: TypeScript/Node instrumentation (OpenAI)

## Prerequisites

- Node.js 18+ (recommended: 20+)
- Python 3.10+

## Run the local API (FastAPI)

From repo root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e apps/local-api

uvicorn trace2test_local_api.app:app --reload --port 4318
```

The API listens on `http://localhost:4318`.

## Run the dashboard (Next.js)

From repo root:

```bash
npm install
npm --workspace apps/dashboard run dev
```

Dashboard runs on `http://localhost:3000`.

