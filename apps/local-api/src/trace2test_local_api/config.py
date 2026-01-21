from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    db_path: Path
    schema_path: Path
    migrations_dir: Path
    cors_allow_origins: list[str]


def load_settings() -> Settings:
    # Default DB goes to repo-relative `.trace2test/trace2test.db` if run from repo root.
    db_path = Path(os.getenv("TRACE2TEST_DB_PATH", ".trace2test/trace2test.db"))
    schema_path = Path(
        os.getenv(
            "TRACE2TEST_SCHEMA_PATH",
            "packages/trace-schema/v1/trace2test.schema.json",
        )
    )
    migrations_dir = Path(os.getenv("TRACE2TEST_MIGRATIONS_DIR", "apps/local-api/migrations"))
    cors_allow_origins = os.getenv("TRACE2TEST_CORS_ORIGINS", "http://localhost:3000").split(
        ","
    )

    return Settings(
        db_path=db_path,
        schema_path=schema_path,
        migrations_dir=migrations_dir,
        cors_allow_origins=[o.strip() for o in cors_allow_origins if o.strip()],
    )

