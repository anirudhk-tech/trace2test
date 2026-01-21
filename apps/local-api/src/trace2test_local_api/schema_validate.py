from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


class SchemaValidator:
    def __init__(self, schema_path: Path) -> None:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        # The schema file is a container of named refs; definitions live in $defs.
        self._schema = schema

    def validate_named(self, name: str, instance: Any) -> None:
        """
        Validate instance against a named definition exposed at the top-level:
        e.g. name in {"TraceCreateRequest","SpanCreateRequest","ArtifactCreateRequest","TraceDetailResponse"}.
        """
        defs = self._schema.get("$defs", {})
        if name not in defs:
            raise ValueError(f"Unknown schema definition: {name}")

        # Validate against a standalone schema that reuses the shared $defs.
        named_schema = {
            "$schema": self._schema.get("$schema"),
            "$id": f"{self._schema.get('$id', '')}#{name}",
            "$defs": defs,
            "$ref": f"#/$defs/{name}",
        }
        Draft202012Validator(named_schema).validate(instance)

