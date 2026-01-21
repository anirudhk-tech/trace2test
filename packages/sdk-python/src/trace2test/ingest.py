from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable
from uuid import uuid4

import httpx

from ._time import utc_now_iso


Redactor = Callable[[Any], Any]


def _identity(x: Any) -> Any:
    return x


@dataclass
class IngestClient:
    api_base_url: str = "http://localhost:4318"
    redactor: Redactor = _identity
    timeout_s: float = 10.0

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=self.api_base_url, timeout=self.timeout_s)

    def create_trace(self, name: str | None = None, tags_json: Any = None, metadata_json: Any = None) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if name is not None:
            payload["name"] = name
        if tags_json is not None:
            payload["tags_json"] = tags_json
        if metadata_json is not None:
            payload["metadata_json"] = metadata_json

        with self._client() as c:
            r = c.post("/v1/traces", json=payload)
            r.raise_for_status()
            return r.json()

    def append_span(self, span: dict[str, Any]) -> None:
        with self._client() as c:
            r = c.post("/v1/spans", json={"span": span})
            r.raise_for_status()

    def attach_artifact(self, artifact: dict[str, Any]) -> None:
        with self._client() as c:
            r = c.post("/v1/artifacts", json={"artifact": artifact})
            r.raise_for_status()


@dataclass
class TraceRun:
    ingest: IngestClient
    trace_id: str
    root_span_id: str

    @classmethod
    def start(cls, ingest: IngestClient, trace_name: str | None = None) -> "TraceRun":
        trace = ingest.create_trace(name=trace_name)
        trace_id = trace["id"]

        root_span_id = str(uuid4())
        root_span = {
            "id": root_span_id,
            "trace_id": trace_id,
            "type": "workflow",
            "name": "agent_run",
            "start_time": utc_now_iso(),
            "status": "ok",
            "attributes_json": {"sdk": "python", "provider": "openai"},
        }
        ingest.append_span(root_span)

        return cls(ingest=ingest, trace_id=trace_id, root_span_id=root_span_id)

