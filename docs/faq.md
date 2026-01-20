# Frequently Asked Questions

## General

### What is Trace2Test?

Trace2Test is a local-first, provider-agnostic testing suite for agentic systems. It records real agent execution traces (LLM calls, tool calls, retrieval, workflow steps), converts them into replayable tests, and runs regression evaluations in CI.

### How is Trace2Test different from other eval frameworks?

Most eval frameworks treat agents as black boxes. Trace2Test treats **tool calls, state machines, workflows, and retrieval** as first-class test targets with specialized assertions.

| Capability | Trace2Test | Generic Evals |
|------------|------------|---------------|
| Tool call testing | Native | Manual setup |
| Workflow assertions | Built-in | Not supported |
| Local-first | Default | Often hosted-first |
| Trace recording | Automatic | Manual logging |

### Is Trace2Test free?

Yes. Trace2Test is open source under the MIT license.

### What LLM providers are supported?

**Currently supported (MVP):**
- OpenAI (chat completions, embeddings)

**Planned:**
- Anthropic
- Google (Gemini)
- Azure OpenAI
- Local models (Ollama, vLLM)

### What frameworks are supported?

**Currently supported:**
- Direct SDK usage (OpenAI Python/Node)

**Planned:**
- LangChain
- LlamaIndex
- CrewAI
- AutoGen

---

## Installation & Setup

### How do I install Trace2Test?

**Python:**
```bash
pip install trace2test
```

**Node.js:**
```bash
npm install trace2test
```

### Where is data stored?

By default, traces are stored in SQLite at `.trace2test/data.db` in your project directory. You can customize this:

```python
t2t = Trace2Test(db_path="/custom/path/traces.db")
```

### Do I need to run a server?

No. Trace2Test is local-first. The SDK writes directly to SQLite. The dashboard and API are optional and run locally when needed.

---

## Trace Recording

### How much overhead does instrumentation add?

Minimal—typically <5ms per LLM call. The SDK captures data asynchronously and doesn't block your application.

### Are streaming responses supported?

Yes. Streaming responses are captured with:
- Time to first token
- Total streaming duration
- Complete assembled response

### Can I record custom spans?

Yes. Use the `span` context manager:

```python
with t2t.span(type="custom", name="my_step") as span:
    result = do_something()
    span.add_artifact("result", result)
```

### How do I handle sensitive data?

Use redaction hooks to mask sensitive patterns:

```python
from trace2test import RedactionConfig

config = RedactionConfig(
    patterns=[r"sk-[a-zA-Z0-9]+"],  # API keys
    fields=["password", "ssn"],
    replacement="[REDACTED]"
)

client = instrument(OpenAI(), redaction=config)
```

---

## Test Conversion

### How do I convert a trace to a test?

**Dashboard:** Open trace → Click "Convert to Test" → Configure assertions → Save

**CLI:**
```bash
trace2test convert <trace-id> --name "my-test" --assertions schema,tool_called
```

### What assertions are available?

| Assertion | Description |
|-----------|-------------|
| `schema` | Output matches JSON Schema |
| `tool_called` | Tool was/wasn't invoked |
| `tool_args` | Tool arguments match schema |
| `cost_budget` | Total cost under threshold |
| `latency_budget` | Total latency under threshold |
| `retrieval_grounding` | Output grounded in retrieved docs |
| `judge` | LLM-as-judge evaluation |

### Can I write custom assertions?

Yes. Implement a validation function:

```python
def my_assertion(trace, config):
    # Your validation logic
    return AssertionResult(passed=True, message="OK")
```

---

## Test Execution

### How do I run tests?

```bash
trace2test run tests/
```

### What output formats are available?

- `json`: Machine-readable results
- `html`: Human-readable report

```bash
trace2test run --format json,html
```

### Can I run tests in parallel?

Yes:
```bash
trace2test run --parallel 4
```

### How is the Agent Reliability Score calculated?

```
Score = (PassRate × 0.4) + (CostScore × 0.3) + (LatencyScore × 0.2) + (GroundingScore × 0.1)
```

- PassRate: Percentage of tests passing
- CostScore: Inverse of cost relative to budget
- LatencyScore: Inverse of latency relative to budget
- GroundingScore: Average retrieval grounding score

---

## CI Integration

### How do I run tests in CI?

See [CI Integration](ci-integration.md) for GitHub Actions, GitLab CI, and other platforms.

### Can Trace2Test post PR comments?

Yes. Configure the GitHub Actions workflow to post summaries with pass/fail status, cost deltas, and trends.

### How do I fail CI if tests regress?

```bash
trace2test run --fail-on-regression --baseline main-results.json
```

Or set a minimum pass rate:
```bash
trace2test report check results.json --min-pass-rate 0.8
```

---

## Troubleshooting

### Traces not appearing in dashboard

1. Ensure `Trace2Test` is initialized before the client is used
2. Check database path is writable
3. Enable debug logging: `TRACE2TEST_DEBUG=1`

### "Database locked" errors

This can happen if multiple processes access the same SQLite file. Solutions:
1. Use separate databases per process
2. Enable WAL mode (done by default)
3. Use async ingestion: `Trace2Test(async_ingest=True)`

### Tool calls not captured

Ensure:
1. Tools are defined in the API call
2. The model actually invoked the tool (check raw response)
3. You're using a supported OpenAI SDK version (>=1.0.0)

### High memory usage

For long-running processes with many traces:
1. Close traces explicitly with `t2t.end_trace()`
2. Use a separate `Trace2Test` instance per request
3. Enable async ingestion to reduce memory pressure

---

## Contributing

### How can I contribute?

See [CONTRIBUTING.md](../CONTRIBUTING.md). We welcome:
- Bug reports and feature requests
- Documentation improvements
- SDK integrations for new providers
- Test cases and examples

### Where do I report security issues?

**Do not** open public issues. Email security concerns to the address in [SECURITY.md](../SECURITY.md).
