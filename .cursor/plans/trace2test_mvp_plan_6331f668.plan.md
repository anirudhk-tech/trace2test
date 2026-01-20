---
name: Trace2Test MVP Plan
overview: Build a local-first universal agentic testing suite that records traces from real agent runs, converts traces into reusable test cases, and runs regression evals in CI with clear reporting.
todos:
  - id: schema-contract
    content: Define Trace2Test trace schema contract + fixtures shared by Python/TS SDKs
    status: pending
  - id: local-api-sqlite
    content: Implement local ingestion API + SQLite storage/migrations for traces, spans, artifacts, tests, runs
    status: pending
    dependencies:
      - schema-contract
  - id: sdk-openai-python
    content: Implement Python OpenAI instrumentation emitting schema-compliant spans/artifacts
    status: pending
    dependencies:
      - schema-contract
  - id: sdk-openai-ts
    content: Implement TS/Node OpenAI instrumentation emitting schema-compliant spans/artifacts
    status: pending
    dependencies:
      - schema-contract
  - id: dashboard-traces
    content: Build Next.js dashboard for listing traces and inspecting span timelines/artifacts
    status: pending
    dependencies:
      - local-api-sqlite
  - id: trace-to-test
    content: Implement trace→test conversion endpoint/logic and persist test cases
    status: pending
    dependencies:
      - local-api-sqlite
  - id: cli-runner-report
    content: Implement CLI to run tests, store results, and produce JSON + HTML report
    status: pending
    dependencies:
      - trace-to-test
  - id: github-actions
    content: Add GitHub Actions workflow to run tests on PR and upload artifacts / comment summary
    status: pending
    dependencies:
      - cli-runner-report
  - id: dashboard-runs-trends
    content: Add dashboard views for test runs and trends + AgentReliabilityScore
    status: pending
    dependencies:
      - cli-runner-report
---

# Trace2Test: Local-First Universal Agentic Testing Suite

## Goals (3-week MVP)

- Record **agent execution traces** (LLM calls, tool calls, retrieval steps, intermediate state) from real runs.
- Convert a trace into a **versioned, replayable test case** with assertions.
- Run tests locally/CI via CLI with an **HTML report** and machine-readable output.

## Non-Goals (for MVP)

- Hosted multi-tenant SaaS, org/user management, billing.
- Supporting every framework/provider; start with **OpenAI** and a provider-agnostic trace format.

## Product Shape (Local-First)

- **SDKs**: Python + TypeScript/Node instrumenters that emit spans/events.
- **Local API + storage**: lightweight service process (or embedded) writing to **SQLite**.
- **UI**: local dashboard to explore traces/tests and results.
- **CLI**: `trace2test` to start/stop recorder, list traces, convert to tests, run evals.

## Architecture Overview

```mermaid
flowchart TD
  userCode[UserAgentApp] --> pySdk[PythonSDK]
  userCode --> tsSdk[TypeScriptSDK]
  pySdk --> ingest[LocalIngestAPI]
  tsSdk --> ingest
  ingest --> store[SQLiteStore]
  ui[LocalDashboard] --> ingest
  cli[Trace2TestCLI] --> ingest
  cli --> runner[LocalEvalRunner]
  runner --> store
  runner --> report[HTML_JSON_Report]
```

## Core Data Model (Provider-Agnostic)

- **Trace**: one end-to-end agent run.
- **Span**: timed unit of work (LLM call, tool call, retrieval, chain step).
- **Event**: structured log records attached to a span/trace.
- **Artifact**: inputs/outputs payloads (prompt, messages, tool args/results, retrieved docs).
- **TestCase**: a stored snapshot derived from a trace with a replay spec and assertions.
- **TestRun**: results of executing one or more test cases at a specific git commit.

SQLite tables (MVP-level):

- `traces(id, created_at, name, tags_json, metadata_json)`
- `spans(id, trace_id, parent_span_id, type, name, start_time, end_time, status, attributes_json)`
- `artifacts(id, trace_id, span_id, kind, content_json, content_text, bytes_path, sha256)`
- `test_cases(id, created_at, name, source_trace_id, replay_spec_json, assertions_json, tags_json)`
- `test_runs(id, created_at, git_sha, environment_json, summary_json)`
- `test_results(id, test_run_id, test_case_id, status, metrics_json, failure_json)`

## Trace Format Contract (Stable Interface)

Define a single JSON schema both SDKs produce (written to ingestion endpoint or file):

- `TraceEnvelope`: trace metadata + list/stream of spans/events.
- Deterministic IDs: UUIDv4 for trace/span; `parent_span_id` for nesting.
- Span `type` enum: `llm`, `tool`, `retrieval`, `workflow`, `guardrail`, `custom`.
- Common attributes:
  - cost: prompt_tokens, completion_tokens, total_tokens, usd_estimate
  - latency: model_latency_ms, total_latency_ms
  - model/provider: provider, model
  - tool: tool_name, tool_args_hash
  - retrieval: top_k, doc_ids

## APIs (Local)

Minimal HTTP API (used by SDK/CLI/UI):

- `POST /v1/traces` create trace
- `POST /v1/spans` append span
- `POST /v1/artifacts` attach artifact
- `GET /v1/traces?limit=&q=` list/search traces
- `GET /v1/traces/{id}` trace detail (timeline)
- `POST /v1/tests/from-trace/{trace_id}` convert trace to test
- `GET /v1/tests` list tests
- `POST /v1/test-runs` create a run record
- `POST /v1/test-runs/{id}/execute` (or CLI-local runner) execute and store results
- `GET /v1/test-runs/{id}` results

## Repo Layout (Proposed)

Single mono-repo for MVP:

- [`apps/local-api/`](apps/local-api/): FastAPI (or minimal HTTP server) + SQLite access
- [`apps/dashboard/`](apps/dashboard/): Next.js local dashboard
- [`packages/sdk-python/`](packages/sdk-python/): Python instrumentation
- [`packages/sdk-ts/`](packages/sdk-ts/): Node instrumentation
- [`packages/cli/`](packages/cli/): `trace2test` CLI (Node or Python; pick one and wrap)
- [`packages/trace-schema/`](packages/trace-schema/): shared JSON schema + fixtures
- [`docs/`](docs/): spec + examples

## Week-by-Week MVP Plan

### Week 1 — Trace Recording + Local Dashboard

**Deliverables**

- Provider-agnostic trace schema + storage.
- Python + TS instrumentation for **OpenAI** calls.
- Local dashboard: list traces, trace timeline, span detail.

**Implementation steps**

- Define trace schema in [`packages/trace-schema/`](packages/trace-schema/) with JSON Schema and golden fixtures.
- Build local ingestion service (FastAPI) in [`apps/local-api/`](apps/local-api/) with SQLite migrations.
- Implement SDKs:
  - Python: wrapper around OpenAI client to capture requests/responses + timing.
  - TS: wrapper around OpenAI SDK to capture requests/responses + timing.
- Dashboard (Next.js) reads from local API:
  - Traces list
  - Trace detail view with nested spans
  - Span artifact viewer (prompt/messages/tool args/outputs)

**Acceptance criteria**

- Running sample agent app produces a trace visible in dashboard with correct nesting and artifacts.

### Week 2 — Trace2Test Conversion + Local Eval Runner

**Deliverables**

- “Convert trace to test” creates a stored test case with assertions.
- CLI runner replays tests and outputs pass/fail + HTML report.

**Test conversion**

- Convert critical spans into replay steps:
  - For MVP, replay only LLM calls deterministically by comparing outputs (or judge).
- Assertion types (MVP slice):
  - schema validation (JSON schema on final output)
  - tool compliance (tool invoked / not invoked)
  - cost/latency gates (thresholds)
  - custom judge (LLM-as-judge) for semantic checks (optional if time)

**Runner**

- `trace2test run` loads test cases, replays, aggregates metrics.
- Outputs:
  - `results.json` (machine)
  - `report.html` (human)

**Acceptance criteria**

- Convert a trace into a test and re-run it with stable results across runs.

### Week 3 — CI Integration + Regression Views

**Deliverables**

- GitHub Actions workflow to run tests on PR.
- PR comment summary from CI.
- Dashboard views for trends across runs.

**CI**

- Add a workflow that installs CLI, runs `trace2test run`, uploads artifacts.
- Optional: PR comment with pass/fail and deltas (cost/latency).

**Dashboard**

- Test runs list
- Test run detail
- Trend lines: pass rate, cost, latency
- Compute a single **AgentReliabilityScore**:
  - score = pass_rate*0.4 + cost_score*0.3 + latency_score*0.2 + grounding_score*0.1
  - grounding_score can be a placeholder in MVP until retrieval metrics land

## Key Risks + Mitigations

- **OpenAI SDK churn**: wrap at the HTTP layer where possible; keep a stable internal event model.
- **Determinism**: prefer assertions that tolerate variance (schema, tool usage, judge) vs strict string equality.
- **Payload sensitivity**: add redaction hooks in SDKs (mask secrets, PII patterns).

## Milestone Demo Script

- Run sample agent with SDK enabled → trace appears in dashboard.
- Click “Convert to test” → generates test with assertions.
- Run `trace2test run` → HTML report.
- Open PR → CI runs and posts summary.