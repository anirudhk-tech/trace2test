from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable


def ensure_parent_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def connect(db_path: Path) -> sqlite3.Connection:
    ensure_parent_dir(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_user_version(conn: sqlite3.Connection) -> int:
    row = conn.execute("PRAGMA user_version;").fetchone()
    return int(row[0]) if row is not None else 0


def apply_migration_sql(conn: sqlite3.Connection, sql: str) -> None:
    conn.executescript(sql)
    conn.commit()


def apply_migrations(conn: sqlite3.Connection, migrations_dir: Path) -> None:
    current = get_user_version(conn)
    # MVP: only 001_init.sql sets PRAGMA user_version = 1. If version is already 1+, no-op.
    if current >= 1:
        return

    migration_path = migrations_dir / "001_init.sql"
    sql = migration_path.read_text(encoding="utf-8")
    apply_migration_sql(conn, sql)


def dumps_json(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def loads_json(value: str | None) -> Any:
    if value is None:
        return None
    return json.loads(value)


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]

