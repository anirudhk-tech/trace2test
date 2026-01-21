from __future__ import annotations

import time
from typing import Any, Callable, cast
from uuid import uuid4

from ._time import utc_now_iso
from .ingest import IngestClient, Redactor, TraceRun


def _safe_model_dump(obj: Any) -> Any:
    # openai responses are Pydantic models in modern SDKs; fall back to __dict__.
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump()
        except Exception:
            pass
    if hasattr(obj, "dict"):
        try:
            return obj.dict()
        except Exception:
            pass
    if isinstance(obj, (dict, list, str, int, float, bool)) or obj is None:
        return obj
    try:
        return obj.__dict__
    except Exception:
        return repr(obj)


def instrument_openai(
    client: Any,
    *,
    api_base_url: str = "http://localhost:4318",
    trace_name: str | None = None,
    redactor: Redactor | None = None,
) -> Any:
    """
    Monkeypatch an OpenAI python client to emit LLM spans/artifacts to the local API.

    Week-1 supported surface:
    - client.chat.completions.create(...)
    """
    ingest = IngestClient(api_base_url=api_base_url, redactor=redactor or (lambda x: x))
    run = TraceRun.start(ingest, trace_name=trace_name)

    # Stash run metadata on the client for debugging / access.
    try:
        setattr(client, "_trace2test_run", run)
    except Exception:
        pass

    # Wrap chat.completions.create if present.
    chat = getattr(client, "chat", None)
    completions = getattr(chat, "completions", None) if chat is not None else None
    orig_create = getattr(completions, "create", None) if completions is not None else None

    if orig_create is None:
        raise ValueError("OpenAI client does not expose chat.completions.create")

    def traced_create(*args: Any, **kwargs: Any) -> Any:
        span_id = str(uuid4())
        start_iso = utc_now_iso()
        start_t = time.perf_counter()

        model = kwargs.get("model")

        request_payload = ingest.redactor(
            {
                "args": args,
                "kwargs": kwargs,
            }
        )

        try:
            resp = orig_create(*args, **kwargs)
            status = "ok"
            return resp
        except Exception as e:
            status = "error"
            resp = e
            raise
        finally:
            end_t = time.perf_counter()
            end_iso = utc_now_iso()
            latency_ms = int((end_t - start_t) * 1000)

            usage: dict[str, Any] | None = None
            if status == "ok":
                try:
                    usage_obj = getattr(cast(Any, resp), "usage", None)
                    if usage_obj is not None:
                        usage = _safe_model_dump(usage_obj)
                except Exception:
                    usage = None

            span: dict[str, Any] = {
                "id": span_id,
                "trace_id": run.trace_id,
                "parent_span_id": run.root_span_id,
                "type": "llm",
                "name": "openai.chat.completions.create",
                "start_time": start_iso,
                "end_time": end_iso,
                "status": status,
                "attributes_json": {
                    "provider": "openai",
                    "model": model,
                    "latency_ms": latency_ms,
                    "usage": usage,
                },
            }

            # Insert span before artifacts so SQLite FK constraints pass.
            ingest.append_span(span)

            ingest.attach_artifact(
                {
                    "id": str(uuid4()),
                    "trace_id": run.trace_id,
                    "span_id": span_id,
                    "kind": "llm_request",
                    "content_json": request_payload,
                }
            )

            if status == "ok":
                ingest.attach_artifact(
                    {
                        "id": str(uuid4()),
                        "trace_id": run.trace_id,
                        "span_id": span_id,
                        "kind": "llm_response",
                        "content_json": ingest.redactor(_safe_model_dump(resp)),
                    }
                )
            else:
                ingest.attach_artifact(
                    {
                        "id": str(uuid4()),
                        "trace_id": run.trace_id,
                        "span_id": span_id,
                        "kind": "llm_response",
                        "content_json": {"error": repr(resp)},
                    }
                )

    # Monkeypatch
    setattr(completions, "create", traced_create)
    return client

