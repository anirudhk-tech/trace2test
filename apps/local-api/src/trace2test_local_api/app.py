from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .config import load_settings
from .db import apply_migrations, connect
from .schema_validate import SchemaValidator
from .storage import (
    get_artifacts_for_trace,
    get_spans_for_trace,
    get_trace,
    insert_artifact,
    insert_span,
    insert_trace,
    list_traces,
)


settings = load_settings()
validator = SchemaValidator(settings.schema_path)

app = FastAPI(title="Trace2Test Local API", version="0.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    # Ensure schema path exists early to avoid confusing runtime failures.
    if not settings.schema_path.exists():
        raise RuntimeError(
            f"Schema not found at {settings.schema_path}. "
            "Set TRACE2TEST_SCHEMA_PATH or run from repo root."
        )
    with connect(settings.db_path) as conn:
        apply_migrations(conn, settings.migrations_dir)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/traces")
def create_trace(payload: dict[str, Any]) -> dict[str, Any]:
    validator.validate_named("TraceCreateRequest", payload)
    now = datetime.now(timezone.utc).isoformat()
    trace = {
        "id": str(uuid4()),
        "created_at": now,
        "name": payload.get("name"),
        "tags_json": payload.get("tags_json"),
        "metadata_json": payload.get("metadata_json"),
    }
    with connect(settings.db_path) as conn:
        insert_trace(conn, trace)
    return trace


@app.post("/v1/spans")
def append_span(payload: dict[str, Any]) -> dict[str, Any]:
    validator.validate_named("SpanCreateRequest", payload)
    span = payload["span"]
    with connect(settings.db_path) as conn:
        try:
            insert_span(conn, span)
        except Exception as e:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(e)) from e
    return {"ok": True}


@app.post("/v1/artifacts")
def attach_artifact(payload: dict[str, Any]) -> dict[str, Any]:
    validator.validate_named("ArtifactCreateRequest", payload)
    artifact = payload["artifact"]
    with connect(settings.db_path) as conn:
        try:
            insert_artifact(conn, artifact)
        except Exception as e:  # pragma: no cover
            raise HTTPException(status_code=400, detail=str(e)) from e
    return {"ok": True}


@app.get("/v1/traces")
def get_traces(
    limit: int = Query(default=50, ge=1, le=500),
    q: str | None = Query(default=None),
) -> dict[str, Any]:
    with connect(settings.db_path) as conn:
        traces = list_traces(conn, limit=limit, q=q)
    return {"traces": traces}


@app.get("/v1/traces/{trace_id}")
def trace_detail(trace_id: str) -> dict[str, Any]:
    with connect(settings.db_path) as conn:
        trace = get_trace(conn, trace_id)
        if trace is None:
            raise HTTPException(status_code=404, detail="Trace not found")
        spans = get_spans_for_trace(conn, trace_id)
        artifacts = get_artifacts_for_trace(conn, trace_id)

    response = {"trace": trace, "spans": spans, "artifacts": artifacts}
    validator.validate_named("TraceDetailResponse", response)
    return response

