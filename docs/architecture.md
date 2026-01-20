# Architecture

This document describes the architecture of Trace2Test, including system components, data flow, and design decisions.

## Design Principles

1. **Local-first**: Full functionality without external services
2. **Provider-agnostic**: Common trace model; provider-specific adapters
3. **Non-invasive**: Minimal changes to existing agent code
4. **Privacy-aware**: Sensitive data stays local; redaction hooks available
5. **CI-native**: Built for automated regression testing

## System Overview

```mermaid
flowchart TB
    subgraph agent [Agent Application]
        app[Your Code]
        sdk[Trace2Test SDK]
    end

    subgraph local [Local Trace2Test Stack]
        api[Ingest API]
        db[(SQLite)]
        dash[Dashboard]
        cli[CLI]
        runner[Eval Runner]
    end

    subgraph outputs [Outputs]
        html[HTML Report]
        json[JSON Results]
        comment[PR Comment]
    end

    app --> sdk
    sdk -->|HTTP POST| api
    api --> db
    db --> dash
    cli --> db
    cli --> runner
    runner --> db
    runner --> html
    runner --> json
    runner --> comment
```

## Components

### SDKs (Python, TypeScript)

The SDKs instrument LLM clients to capture:

- Request parameters (model, messages, tools, temperature, etc.)
- Response data (completions, tool calls, usage)
- Timing (request start, first token, completion)
- Errors and retries

**Key design choices:**

- **Wrapper pattern**: `instrument(client)` returns a wrapped client that behaves identically
- **Span creation**: Each LLM call creates a span; tool calls create child spans
- **Async-safe**: Works with both sync and async clients
- **Minimal dependencies**: Only requires the target SDK (e.g., `openai`)

```
┌─────────────────────────────────────────────────────────┐
│                    Your Agent Code                       │
├─────────────────────────────────────────────────────────┤
│              Instrumented Client (Wrapper)               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │ Pre-request │→ │ Original    │→ │ Post-request│     │
│  │ Hook        │  │ Client Call │  │ Hook        │     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
│         │                                   │           │
│         └───────────┬───────────────────────┘           │
│                     ▼                                   │
│              Span/Artifact Creation                     │
├─────────────────────────────────────────────────────────┤
│                   Ingest Client                         │
│              (HTTP POST to local API)                   │
└─────────────────────────────────────────────────────────┘
```

### Ingest API

A lightweight HTTP API that receives trace data from SDKs:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/traces` | POST | Create a new trace |
| `/v1/traces` | GET | List traces (with filtering) |
| `/v1/traces/{id}` | GET | Get trace with all spans |
| `/v1/spans` | POST | Append a span to a trace |
| `/v1/artifacts` | POST | Attach an artifact to a span |
| `/v1/tests` | GET/POST | List/create test cases |
| `/v1/tests/from-trace/{id}` | POST | Convert trace to test |
| `/v1/test-runs` | GET/POST | List/create test runs |
| `/v1/test-runs/{id}` | GET | Get run results |

**Implementation**: FastAPI (Python) for simplicity and async support. Runs as a background process or embedded in the SDK for zero-config usage.

### SQLite Storage

Local storage using SQLite for portability and zero-config setup.

**Schema overview:**

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   traces    │────<│    spans    │────<│  artifacts  │
└─────────────┘     └─────────────┘     └─────────────┘
       │
       │
       ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ test_cases  │────<│  test_runs  │────<│test_results │
└─────────────┘     └─────────────┘     └─────────────┘
```

**Tables:**

```sql
-- Traces: top-level agent runs
CREATE TABLE traces (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    name TEXT,
    tags JSON,
    metadata JSON,
    status TEXT DEFAULT 'running'  -- running, completed, failed
);

-- Spans: units of work within a trace
CREATE TABLE spans (
    id TEXT PRIMARY KEY,
    trace_id TEXT REFERENCES traces(id),
    parent_span_id TEXT REFERENCES spans(id),
    type TEXT,  -- llm, tool, retrieval, workflow, guardrail, custom
    name TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    status TEXT,  -- ok, error
    attributes JSON,
    error JSON
);

-- Artifacts: payloads attached to spans
CREATE TABLE artifacts (
    id TEXT PRIMARY KEY,
    trace_id TEXT REFERENCES traces(id),
    span_id TEXT REFERENCES spans(id),
    kind TEXT,  -- input, output, tool_args, tool_result, retrieved_docs
    content JSON,
    content_text TEXT,  -- for full-text search
    sha256 TEXT
);

-- Test cases: replayable test definitions
CREATE TABLE test_cases (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    name TEXT UNIQUE,
    source_trace_id TEXT REFERENCES traces(id),
    replay_spec JSON,
    assertions JSON,
    tags JSON
);

-- Test runs: execution records
CREATE TABLE test_runs (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    git_sha TEXT,
    git_branch TEXT,
    environment JSON,
    summary JSON  -- pass_count, fail_count, total_cost, total_latency, score
);

-- Test results: per-case results within a run
CREATE TABLE test_results (
    id TEXT PRIMARY KEY,
    test_run_id TEXT REFERENCES test_runs(id),
    test_case_id TEXT REFERENCES test_cases(id),
    status TEXT,  -- pass, fail, error, skip
    metrics JSON,  -- cost, latency, tokens
    failure JSON,  -- assertion_type, expected, actual, message
    trace_id TEXT REFERENCES traces(id)  -- link to replay trace
);
```

### Dashboard

A Next.js application for exploring traces, tests, and results.

**Views:**

1. **Traces List**: Searchable/filterable list of recorded traces
2. **Trace Detail**: Timeline visualization of spans with drill-down
3. **Span Inspector**: View inputs, outputs, tool args, retrieved docs
4. **Tests List**: All test cases with source trace links
5. **Test Runs**: Historical runs with pass/fail breakdown
6. **Trends**: Charts for pass rate, cost, latency over time

**Data fetching**: TanStack Query against the local Ingest API.

### CLI

Command-line interface for all Trace2Test operations:

```
trace2test
├── dashboard          # Start local dashboard
├── traces
│   ├── list          # List recorded traces
│   └── show <id>     # Show trace details
├── convert <id>      # Convert trace to test case
├── tests
│   ├── list          # List test cases
│   └── show <id>     # Show test case details
├── run [path]        # Run test cases
│   ├── --output      # Output file path
│   ├── --format      # json, html, or both
│   ├── --filter      # Filter by tag or name
│   └── --parallel    # Parallel execution count
└── config            # Manage configuration
```

### Eval Runner

Executes test cases and produces results:

```
┌─────────────────────────────────────────────────────────┐
│                      Eval Runner                         │
├─────────────────────────────────────────────────────────┤
│  1. Load test cases from SQLite                         │
│  2. For each test case:                                 │
│     a. Set up replay environment                        │
│     b. Execute agent with recorded inputs               │
│     c. Capture new trace                                │
│     d. Run assertions against new trace                 │
│     e. Record pass/fail + metrics                       │
│  3. Aggregate results                                   │
│  4. Compute reliability score                           │
│  5. Generate reports (JSON, HTML)                       │
└─────────────────────────────────────────────────────────┘
```

**Replay modes:**

- **Live replay**: Re-run the agent with the same inputs, compare outputs
- **Mock replay**: Use recorded responses to test deterministic workflows
- **Hybrid**: Live LLM calls, mocked external tools

## Data Flow

### Recording Flow

```mermaid
sequenceDiagram
    participant App as Agent App
    participant SDK as Trace2Test SDK
    participant API as Ingest API
    participant DB as SQLite

    App->>SDK: client.chat.completions.create()
    SDK->>API: POST /v1/traces (create trace)
    API->>DB: INSERT INTO traces
    SDK->>SDK: Call original OpenAI client
    SDK->>API: POST /v1/spans (LLM span)
    API->>DB: INSERT INTO spans
    SDK->>API: POST /v1/artifacts (input/output)
    API->>DB: INSERT INTO artifacts
    SDK-->>App: Return response
```

### Test Execution Flow

```mermaid
sequenceDiagram
    participant CLI as CLI
    participant Runner as Eval Runner
    participant DB as SQLite
    participant Agent as Agent Code
    participant LLM as OpenAI API

    CLI->>Runner: run tests/
    Runner->>DB: Load test cases
    loop For each test case
        Runner->>DB: Load source trace inputs
        Runner->>Agent: Execute with inputs
        Agent->>LLM: LLM call
        LLM-->>Agent: Response
        Agent-->>Runner: Result + new trace
        Runner->>Runner: Run assertions
        Runner->>DB: Store test result
    end
    Runner->>CLI: Generate report
```

## Assertion Architecture

Assertions are pluggable validators that run against a replay trace:

```python
class Assertion(Protocol):
    type: str
    
    def validate(self, trace: Trace, config: dict) -> AssertionResult:
        """Returns pass/fail with details."""
        ...

@dataclass
class AssertionResult:
    passed: bool
    assertion_type: str
    message: str
    expected: Any = None
    actual: Any = None
    details: dict = None
```

**Built-in assertions:**

| Type | Config | Validates |
|------|--------|-----------|
| `schema` | `{"schema": {...}}` | Final output matches JSON Schema |
| `tool_called` | `{"tool": "name", "required": true}` | Tool was/wasn't invoked |
| `tool_args` | `{"tool": "name", "schema": {...}}` | Tool arguments match schema |
| `cost_budget` | `{"max_usd": 0.50}` | Total cost under threshold |
| `latency_budget` | `{"max_ms": 10000}` | Total latency under threshold |
| `retrieval_grounding` | `{"min_score": 0.8}` | Output grounded in retrieved docs |
| `judge` | `{"prompt": "...", "model": "..."}` | LLM judge returns positive |

## Future Architecture (Hosted Mode)

The local-first architecture is designed to scale into a hosted SaaS:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   SDK (Local)   │────>│  Hosted Ingest  │────>│   PostgreSQL    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                        │
┌─────────────────┐     ┌─────────────────┐            │
│   CLI (Local)   │────>│  Hosted API     │<───────────┘
└─────────────────┘     └─────────────────┘
                                │
                        ┌───────┴───────┐
                        │  Hosted Dash  │
                        └───────────────┘
```

Changes for hosted mode:
- Replace SQLite with PostgreSQL
- Add authentication (API keys, OAuth)
- Add multi-tenancy (org/project scoping)
- Add rate limiting and usage tracking
- Deploy to Render/Vercel/AWS
