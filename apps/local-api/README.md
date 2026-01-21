# `apps/local-api`

Local ingestion API + SQLite persistence for Trace2Test.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e apps/local-api

uvicorn trace2test_local_api.app:app --reload --port 4318
```

## Config

- `TRACE2TEST_DB_PATH` (optional): path to SQLite database file.\n+  - default: `.trace2test/trace2test.db` (relative to repo root if you run from repo root)\n+
