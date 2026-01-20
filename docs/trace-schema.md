# Trace Schema

This document specifies the Trace2Test trace format—the contract between SDKs, the ingest API, and the storage layer.

## Overview

A **trace** represents one end-to-end agent execution. It contains a tree of **spans** (units of work) and **artifacts** (input/output payloads).

```
Trace
├── Span (LLM call)
│   ├── Artifact (input: messages)
│   ├── Artifact (output: completion)
│   └── Span (tool call)
│       ├── Artifact (tool_args)
│       └── Artifact (tool_result)
├── Span (retrieval)
│   └── Artifact (retrieved_docs)
└── Span (workflow step)
```

## Trace Envelope

The top-level structure sent to the ingest API:

```json
{
  "id": "trc_abc123def456",
  "name": "travel-agent-run",
  "created_at": "2026-01-20T10:30:00Z",
  "status": "completed",
  "tags": ["production", "travel"],
  "metadata": {
    "user_id": "usr_789",
    "session_id": "sess_012",
    "environment": "staging"
  },
  "spans": [
    { "...span objects..." }
  ]
}
```

### Trace Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier (UUIDv4, prefixed `trc_`) |
| `name` | string | No | Human-readable name for the trace |
| `created_at` | ISO 8601 timestamp | Yes | When the trace started |
| `status` | enum | Yes | `running`, `completed`, `failed` |
| `tags` | string[] | No | Arbitrary tags for filtering |
| `metadata` | object | No | Arbitrary key-value metadata |
| `spans` | Span[] | Yes | Array of root-level spans |

## Span

A span represents a timed unit of work within a trace.

```json
{
  "id": "spn_xyz789abc012",
  "trace_id": "trc_abc123def456",
  "parent_span_id": null,
  "type": "llm",
  "name": "chat_completion",
  "start_time": "2026-01-20T10:30:00.100Z",
  "end_time": "2026-01-20T10:30:02.500Z",
  "status": "ok",
  "attributes": {
    "provider": "openai",
    "model": "gpt-4",
    "prompt_tokens": 150,
    "completion_tokens": 200,
    "total_tokens": 350,
    "cost_usd": 0.0105,
    "latency_ms": 2400
  },
  "error": null,
  "artifacts": [
    { "...artifact objects..." }
  ]
}
```

### Span Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier (UUIDv4, prefixed `spn_`) |
| `trace_id` | string | Yes | Parent trace ID |
| `parent_span_id` | string | No | Parent span ID (null for root spans) |
| `type` | enum | Yes | Span type (see below) |
| `name` | string | Yes | Human-readable name |
| `start_time` | ISO 8601 | Yes | When the span started |
| `end_time` | ISO 8601 | No | When the span ended (null if running) |
| `status` | enum | Yes | `ok`, `error` |
| `attributes` | object | No | Type-specific attributes |
| `error` | object | No | Error details if status is `error` |
| `artifacts` | Artifact[] | No | Attached artifacts |

### Span Types

| Type | Description | Typical Attributes |
|------|-------------|-------------------|
| `llm` | LLM API call | provider, model, tokens, cost, latency |
| `tool` | Tool/function call | tool_name, tool_args_hash |
| `retrieval` | Document retrieval | query, top_k, doc_count |
| `workflow` | Workflow/chain step | step_name, step_index |
| `guardrail` | Safety/validation check | guardrail_name, passed |
| `custom` | User-defined span | (user-defined) |

### Type-Specific Attributes

#### LLM Span Attributes

```json
{
  "provider": "openai",
  "model": "gpt-4",
  "prompt_tokens": 150,
  "completion_tokens": 200,
  "total_tokens": 350,
  "cost_usd": 0.0105,
  "latency_ms": 2400,
  "temperature": 0.7,
  "max_tokens": 1000,
  "stream": false,
  "finish_reason": "stop"
}
```

#### Tool Span Attributes

```json
{
  "tool_name": "search_flights",
  "tool_args_hash": "sha256:abc123...",
  "execution_time_ms": 150,
  "success": true
}
```

#### Retrieval Span Attributes

```json
{
  "query": "flights to Tokyo",
  "top_k": 5,
  "doc_count": 5,
  "index_name": "travel-docs",
  "retriever_type": "vector"
}
```

## Artifact

An artifact is a payload attached to a span (inputs, outputs, intermediate data).

```json
{
  "id": "art_def456ghi789",
  "trace_id": "trc_abc123def456",
  "span_id": "spn_xyz789abc012",
  "kind": "input",
  "content": {
    "messages": [
      {"role": "system", "content": "You are a travel assistant."},
      {"role": "user", "content": "Find flights to Tokyo"}
    ]
  },
  "sha256": "abc123def456..."
}
```

### Artifact Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier (UUIDv4, prefixed `art_`) |
| `trace_id` | string | Yes | Parent trace ID |
| `span_id` | string | Yes | Parent span ID |
| `kind` | enum | Yes | Artifact kind (see below) |
| `content` | object | Yes | The actual payload |
| `content_text` | string | No | Flattened text for search |
| `sha256` | string | No | Content hash for deduplication |

### Artifact Kinds

| Kind | Description | Typical Content |
|------|-------------|-----------------|
| `input` | Input to a span | Messages array, query string |
| `output` | Output from a span | Completion, response object |
| `tool_args` | Tool call arguments | Function arguments object |
| `tool_result` | Tool call result | Function return value |
| `retrieved_docs` | Retrieved documents | Array of document objects |
| `custom` | User-defined artifact | (user-defined) |

## Error Object

When a span has `status: "error"`, the error field contains:

```json
{
  "type": "openai.RateLimitError",
  "message": "Rate limit exceeded",
  "code": "rate_limit_exceeded",
  "stack": "Traceback (most recent call last):\n  ..."
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | Yes | Error class/type name |
| `message` | string | Yes | Error message |
| `code` | string | No | Error code if available |
| `stack` | string | No | Stack trace (redacted in production) |

## ID Format

All IDs use UUIDv4 with a type prefix for readability:

| Type | Prefix | Example |
|------|--------|---------|
| Trace | `trc_` | `trc_550e8400-e29b-41d4-a716-446655440000` |
| Span | `spn_` | `spn_6ba7b810-9dad-11d1-80b4-00c04fd430c8` |
| Artifact | `art_` | `art_6ba7b811-9dad-11d1-80b4-00c04fd430c8` |
| Test Case | `tst_` | `tst_6ba7b812-9dad-11d1-80b4-00c04fd430c8` |
| Test Run | `run_` | `run_6ba7b813-9dad-11d1-80b4-00c04fd430c8` |

## Timestamps

All timestamps are ISO 8601 in UTC:

```
2026-01-20T10:30:00.123Z
```

Millisecond precision is recommended but not required.

## Cost Calculation

Cost is calculated using published pricing:

```python
def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    pricing = {
        "gpt-4": {"prompt": 0.03, "completion": 0.06},  # per 1K tokens
        "gpt-4-turbo": {"prompt": 0.01, "completion": 0.03},
        "gpt-3.5-turbo": {"prompt": 0.0005, "completion": 0.0015},
        # ... more models
    }
    rates = pricing.get(model, {"prompt": 0, "completion": 0})
    return (prompt_tokens * rates["prompt"] + completion_tokens * rates["completion"]) / 1000
```

SDKs should include cost estimates; the API may recalculate for consistency.

## Redaction

Traces may contain sensitive data. The SDK supports redaction hooks:

```python
from trace2test import instrument, RedactionConfig

config = RedactionConfig(
    redact_patterns=[
        r"sk-[a-zA-Z0-9]+",  # OpenAI API keys
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Emails
    ],
    redact_fields=["password", "ssn", "credit_card"],
    replacement="[REDACTED]"
)

client = instrument(OpenAI(), redaction=config)
```

Redacted content is replaced before storage; original values are never persisted.

## Example: Full Trace

```json
{
  "id": "trc_550e8400-e29b-41d4-a716-446655440000",
  "name": "travel-booking-agent",
  "created_at": "2026-01-20T10:30:00Z",
  "status": "completed",
  "tags": ["production", "travel"],
  "metadata": {
    "user_id": "usr_123",
    "session_id": "sess_456"
  },
  "spans": [
    {
      "id": "spn_001",
      "trace_id": "trc_550e8400-e29b-41d4-a716-446655440000",
      "parent_span_id": null,
      "type": "llm",
      "name": "initial_planning",
      "start_time": "2026-01-20T10:30:00.100Z",
      "end_time": "2026-01-20T10:30:02.500Z",
      "status": "ok",
      "attributes": {
        "provider": "openai",
        "model": "gpt-4",
        "prompt_tokens": 150,
        "completion_tokens": 200,
        "total_tokens": 350,
        "cost_usd": 0.0165,
        "latency_ms": 2400
      },
      "artifacts": [
        {
          "id": "art_001",
          "trace_id": "trc_550e8400-e29b-41d4-a716-446655440000",
          "span_id": "spn_001",
          "kind": "input",
          "content": {
            "messages": [
              {"role": "system", "content": "You are a travel booking assistant."},
              {"role": "user", "content": "Book a flight from NYC to Tokyo for March 15th"}
            ]
          }
        },
        {
          "id": "art_002",
          "trace_id": "trc_550e8400-e29b-41d4-a716-446655440000",
          "span_id": "spn_001",
          "kind": "output",
          "content": {
            "choices": [
              {
                "message": {
                  "role": "assistant",
                  "content": null,
                  "tool_calls": [
                    {
                      "id": "call_123",
                      "type": "function",
                      "function": {
                        "name": "search_flights",
                        "arguments": "{\"origin\": \"NYC\", \"destination\": \"TYO\", \"date\": \"2026-03-15\"}"
                      }
                    }
                  ]
                }
              }
            ]
          }
        }
      ]
    },
    {
      "id": "spn_002",
      "trace_id": "trc_550e8400-e29b-41d4-a716-446655440000",
      "parent_span_id": "spn_001",
      "type": "tool",
      "name": "search_flights",
      "start_time": "2026-01-20T10:30:02.510Z",
      "end_time": "2026-01-20T10:30:02.800Z",
      "status": "ok",
      "attributes": {
        "tool_name": "search_flights",
        "execution_time_ms": 290
      },
      "artifacts": [
        {
          "id": "art_003",
          "trace_id": "trc_550e8400-e29b-41d4-a716-446655440000",
          "span_id": "spn_002",
          "kind": "tool_args",
          "content": {
            "origin": "NYC",
            "destination": "TYO",
            "date": "2026-03-15"
          }
        },
        {
          "id": "art_004",
          "trace_id": "trc_550e8400-e29b-41d4-a716-446655440000",
          "span_id": "spn_002",
          "kind": "tool_result",
          "content": {
            "flights": [
              {"airline": "ANA", "price": 1200, "departure": "10:00"},
              {"airline": "JAL", "price": 1150, "departure": "14:30"}
            ]
          }
        }
      ]
    }
  ]
}
```

## Schema Versioning

The schema version is tracked in the trace envelope:

```json
{
  "schema_version": "1.0.0",
  "id": "trc_...",
  ...
}
```

Breaking changes increment the major version. The API will support multiple schema versions during migration periods.
