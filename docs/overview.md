# Overview

Trace2Test is a **universal testing suite for agentic systems**. It provides the infrastructure to:

- **Record** real agent execution traces (LLM calls, tool calls, retrieval, workflow steps)
- **Convert** traces into replayable, versioned test cases with assertions
- **Run** regression tests locally and in CI with comprehensive reporting
- **Track** reliability scores, cost trends, and latency over time

## The Problem

Agent systems are notoriously hard to test:

- **Non-deterministic**: LLM outputs vary between runs
- **Multi-step**: Agents chain multiple calls with complex control flow
- **Tool-dependent**: Correctness depends on which tools are called and how
- **Expensive**: Running full agent flows for every test is costly
- **Opaque**: Traditional testing frameworks don't understand agent patterns

Existing eval frameworks treat agents as black boxes, measuring only final outputs. But agent quality depends on **how** the agent works—which tools it calls, in what order, with what arguments.

## The Solution

Trace2Test instruments your agent code to capture detailed execution traces, then lets you convert those traces into comprehensive tests.

```
┌─────────────────────────────────────────────────────────────┐
│                     Your Agent Code                          │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐  │
│  │  LLM    │ →  │  Tool   │ →  │  LLM    │ →  │ Output  │  │
│  │  Call   │    │  Call   │    │  Call   │    │         │  │
│  └─────────┘    └─────────┘    └─────────┘    └─────────┘  │
└─────────────────────────────────────────────────────────────┘
        │               │               │               │
        ▼               ▼               ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│                    Trace2Test Trace                          │
│  Span (LLM) → Span (Tool) → Span (LLM) → Artifacts          │
│  + timing, tokens, cost, inputs, outputs                     │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│                      Test Case                               │
│  Replay spec + Assertions (schema, tools, cost, latency)    │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│                      CI Pipeline                             │
│  Run tests → Generate report → Post PR comment → Track      │
└─────────────────────────────────────────────────────────────┘
```

## Who It's For

- **AI engineers** shipping production agents who need regression testing
- **Research teams** validating agent architectures with reproducible evals
- **Startups** building agent-native products who need quality gates
- **Enterprise teams** operating multi-agent systems with compliance requirements

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Trace** | A complete agent execution—a tree of spans representing all work done |
| **Span** | A unit of work: LLM call, tool call, retrieval, workflow step |
| **Artifact** | Data attached to spans: inputs, outputs, tool arguments, retrieved docs |
| **Test Case** | A saved trace snapshot with replay spec and assertions |
| **Assertion** | A validation rule: schema match, tool compliance, cost/latency budgets |
| **Test Run** | Results from executing test cases at a point in time |

## Design Principles

### Local-First

Trace2Test works entirely on your machine. No accounts, no hosted services, no data leaving your environment. Just install the SDK and start tracing.

### Provider-Agnostic

A common trace format that works across LLM providers and frameworks. Start with OpenAI today, add Anthropic tomorrow—your tests stay the same.

### Agent-Aware Assertions

Purpose-built assertions for agent systems: tool call compliance, workflow validation, retrieval grounding. Not just "does the output match a string."

### CI-Native

Designed to run in automated pipelines with machine-readable output, PR comments, and trend tracking. Catch regressions before they reach production.

### Privacy-Aware

Traces may contain sensitive data. Redaction hooks strip API keys, PII, and custom patterns before storage. Your traces, your control.

## Quick Example

```python
from trace2test import Trace2Test, instrument
from openai import OpenAI

# 1. Initialize and instrument
t2t = Trace2Test()
client = instrument(OpenAI(), trace2test=t2t)

# 2. Run your agent (traces captured automatically)
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Book a flight to Tokyo"}],
    tools=[...]
)

# 3. View in dashboard
# $ trace2test dashboard

# 4. Convert trace to test
# $ trace2test convert <trace-id> --name "booking-flow" --assertions schema,tool_called

# 5. Run tests in CI
# $ trace2test run tests/
```

## Next Steps

- [Getting Started](getting-started.md): Install and record your first trace
- [Architecture](architecture.md): Understand the system design
- [Trace Schema](trace-schema.md): Learn the span and artifact format
- [Assertions](assertions.md): Explore available assertion types
- [CLI Reference](cli.md): Full command documentation
