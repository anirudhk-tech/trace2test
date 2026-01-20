# Trace2Test

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**Trace2Test** is a local-first, provider-agnostic **universal testing suite for agentic systems**. Record real agent execution traces, convert them into replayable tests, and run regression evals in CI with clear reporting.

```
Agent Run → Trace Recording → Test Conversion → CI Regression → Reliability Score
```

## Why Trace2Test?

Traditional evals treat agent systems as a black box. Trace2Test treats **tool calls, state machines, deterministic workflows, and retrieval** as first-class test targets.

| Capability | Trace2Test | Generic Eval Frameworks |
|------------|------------|------------------------|
| Tool call compliance | First-class | Afterthought |
| Workflow/state machine testing | Native support | Not supported |
| Retrieval grounding metrics | Built-in | Manual setup |
| Cost/latency gates | Assertions | External tooling |
| Local-first operation | Default | Hosted-first |

## Quick Start

### 1. Install the SDK

**Python**
```bash
pip install trace2test
```

**TypeScript/Node**
```bash
npm install trace2test
```

### 2. Instrument your agent

**Python (OpenAI)**
```python
from trace2test import instrument
from openai import OpenAI

client = instrument(OpenAI())  # Wraps client with tracing

# Your agent code runs as normal
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Plan a trip to Tokyo"}]
)
```

**TypeScript (OpenAI)**
```typescript
import { instrument } from 'trace2test';
import OpenAI from 'openai';

const client = instrument(new OpenAI());

const response = await client.chat.completions.create({
  model: 'gpt-4',
  messages: [{ role: 'user', content: 'Plan a trip to Tokyo' }],
});
```

### 3. View traces in the dashboard

```bash
trace2test dashboard
# Opens http://localhost:3000
```

### 4. Convert a trace to a test

```bash
trace2test convert <trace-id> --name "trip-planning-baseline"
```

### 5. Run tests

```bash
trace2test run tests/
# Outputs: results.json + report.html
```

## Core Concepts

| Concept | Description |
|---------|-------------|
| **Trace** | One end-to-end agent run (a tree of spans) |
| **Span** | A timed unit of work: LLM call, tool call, retrieval, workflow step |
| **Artifact** | Input/output payloads attached to spans (messages, tool args, retrieved docs) |
| **TestCase** | A stored snapshot derived from a trace + replay spec + assertions |
| **TestRun** | Results of executing test cases at a point in time (optionally tied to a git commit) |

## Architecture

```mermaid
flowchart TD
    subgraph agent [Your Agent Application]
        code[Agent Code]
    end

    subgraph sdks [Trace2Test SDKs]
        py[Python SDK]
        ts[TypeScript SDK]
    end

    subgraph core [Trace2Test Core]
        api[Local Ingest API]
        store[(SQLite Store)]
        runner[Eval Runner]
    end

    subgraph outputs [Outputs]
        dash[Dashboard]
        report[HTML/JSON Report]
        ci[CI Integration]
    end

    code --> py
    code --> ts
    py --> api
    ts --> api
    api --> store
    store --> dash
    store --> runner
    runner --> report
    runner --> ci
```

## Assertion Types

Trace2Test ships with assertion primitives designed for agentic systems:

| Assertion | Description | Example |
|-----------|-------------|---------|
| `schema` | Validate output against JSON Schema | Final response must match `TripPlan` schema |
| `tool_called` | Assert a tool was/wasn't invoked | `search_flights` must be called |
| `tool_args` | Validate tool arguments | `destination` arg must be a valid city |
| `cost_budget` | Total cost under threshold | Run must cost < $0.50 |
| `latency_budget` | Total latency under threshold | Run must complete in < 10s |
| `retrieval_grounding` | Retrieved docs support output | Claims must cite retrieved documents |
| `judge` | LLM-as-judge semantic check | Output must be "helpful and accurate" |

## CI Integration

**GitHub Actions**
```yaml
- name: Run Trace2Test
  run: |
    pip install trace2test
    trace2test run tests/ --output results.json

- name: Upload Report
  uses: actions/upload-artifact@v4
  with:
    name: trace2test-report
    path: report.html
```

Trace2Test can post PR comments with pass/fail summaries, cost deltas, and latency trends.

## Agent Reliability Score

Trace2Test computes a single **Agent Reliability Score** (0-100) for each test run:

```
Score = (PassRate × 0.4) + (CostScore × 0.3) + (LatencyScore × 0.2) + (GroundingScore × 0.1)
```

Track this score over time to catch regressions before they reach production.

## Repository Structure

```
trace2test/
├── apps/
│   ├── local-api/       # FastAPI ingestion + SQLite storage
│   └── dashboard/       # Next.js local dashboard
├── packages/
│   ├── sdk-python/      # Python instrumentation
│   ├── sdk-ts/          # TypeScript/Node instrumentation
│   ├── cli/             # trace2test CLI
│   └── trace-schema/    # Shared JSON schema + fixtures
├── docs/                # Documentation (Markdown)
├── examples/            # Example agent integrations
└── tests/               # Test fixtures and integration tests
```

## Documentation

| Document | Description |
|----------|-------------|
| [Overview](docs/overview.md) | High-level introduction |
| [Getting Started](docs/getting-started.md) | Installation and first trace |
| [Architecture](docs/architecture.md) | System design and data flow |
| [Trace Schema](docs/trace-schema.md) | Span/artifact format specification |
| [CLI Reference](docs/cli.md) | Command-line interface |
| [Assertions](docs/assertions.md) | Assertion types and usage |
| [CI Integration](docs/ci-integration.md) | GitHub Actions, GitLab CI, etc. |
| [Python SDK](docs/sdk/python.md) | Python instrumentation guide |
| [TypeScript SDK](docs/sdk/typescript.md) | Node/TS instrumentation guide |
| [FAQ](docs/faq.md) | Frequently asked questions |

## Integrations

**Supported Providers (MVP)**
- OpenAI (chat completions, embeddings, assistants)

**Planned Providers**
- Anthropic
- Google (Gemini)
- Azure OpenAI
- Local models (Ollama, vLLM)

**Planned Frameworks**
- LangChain
- LlamaIndex
- CrewAI
- AutoGen

## Roadmap

- [x] Project scaffolding and documentation
- [ ] **Week 1**: Trace recording + local dashboard
- [ ] **Week 2**: Trace → test conversion + CLI runner
- [ ] **Week 3**: CI integration + regression views

See [CHANGELOG.md](CHANGELOG.md) for release history.

## Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Before contributing, please read our [Code of Conduct](CODE_OF_CONDUCT.md).

## Security

For security vulnerabilities, **do not** open a public issue. See [SECURITY.md](SECURITY.md) for responsible disclosure instructions.

## Support

- [FAQ](docs/faq.md)
- [GitHub Issues](https://github.com/trace2test/trace2test/issues)
- [Support Policy](SUPPORT.md)

## Governance

This project follows open governance. See [GOVERNANCE.md](GOVERNANCE.md) and [MAINTAINERS.md](MAINTAINERS.md).

## License

MIT — see [LICENSE](LICENSE).

---

**Built for the engineers shipping production agents.**