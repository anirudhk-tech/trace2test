from __future__ import annotations

import sqlite3
from typing import Any

from .db import dumps_json, loads_json


def insert_trace(conn: sqlite3.Connection, trace: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO traces (id, created_at, name, tags_json, metadata_json)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            trace["id"],
            trace["created_at"],
            trace.get("name"),
            dumps_json(trace.get("tags_json")),
            dumps_json(trace.get("metadata_json")),
        ),
    )
    conn.commit()


def insert_span(conn: sqlite3.Connection, span: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO spans (id, trace_id, parent_span_id, type, name, start_time, end_time, status, attributes_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            span["id"],
            span["trace_id"],
            span.get("parent_span_id"),
            span["type"],
            span.get("name"),
            span["start_time"],
            span.get("end_time"),
            span.get("status"),
            dumps_json(span.get("attributes_json")),
        ),
    )
    conn.commit()


def insert_artifact(conn: sqlite3.Connection, artifact: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO artifacts (id, trace_id, span_id, kind, content_json, content_text, bytes_path, sha256)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            artifact["id"],
            artifact["trace_id"],
            artifact.get("span_id"),
            artifact["kind"],
            dumps_json(artifact.get("content_json")),
            artifact.get("content_text"),
            artifact.get("bytes_path"),
            artifact.get("sha256"),
        ),
    )
    conn.commit()


def list_traces(conn: sqlite3.Connection, limit: int = 50, q: str | None = None) -> list[dict[str, Any]]:
    params: list[Any] = []
    where = ""
    if q:
        where = "WHERE name LIKE ?"
        params.append(f"%{q}%")

    rows = conn.execute(
        f"""
        SELECT id, created_at, name, tags_json, metadata_json
        FROM traces
        {where}
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (*params, limit),
    ).fetchall()

    out: list[dict[str, Any]] = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "name": r["name"],
                "tags_json": loads_json(r["tags_json"]),
                "metadata_json": loads_json(r["metadata_json"]),
            }
        )
    return out


def get_trace(conn: sqlite3.Connection, trace_id: str) -> dict[str, Any] | None:
    r = conn.execute(
        "SELECT id, created_at, name, tags_json, metadata_json FROM traces WHERE id = ?",
        (trace_id,),
    ).fetchone()
    if r is None:
        return None
    return {
        "id": r["id"],
        "created_at": r["created_at"],
        "name": r["name"],
        "tags_json": loads_json(r["tags_json"]),
        "metadata_json": loads_json(r["metadata_json"]),
    }


def get_spans_for_trace(conn: sqlite3.Connection, trace_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT id, trace_id, parent_span_id, type, name, start_time, end_time, status, attributes_json
        FROM spans
        WHERE trace_id = ?
        ORDER BY start_time ASC
        """,
        (trace_id,),
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "trace_id": r["trace_id"],
                "parent_span_id": r["parent_span_id"],
                "type": r["type"],
                "name": r["name"],
                "start_time": r["start_time"],
                "end_time": r["end_time"],
                "status": r["status"],
                "attributes_json": loads_json(r["attributes_json"]),
            }
        )
    return out


def get_artifacts_for_trace(conn: sqlite3.Connection, trace_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT id, trace_id, span_id, kind, content_json, content_text, bytes_path, sha256
        FROM artifacts
        WHERE trace_id = ?
        ORDER BY id ASC
        """,
        (trace_id,),
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "trace_id": r["trace_id"],
                "span_id": r["span_id"],
                "kind": r["kind"],
                "content_json": loads_json(r["content_json"]),
                "content_text": r["content_text"],
                "bytes_path": r["bytes_path"],
                "sha256": r["sha256"],
            }
        )
    return out

