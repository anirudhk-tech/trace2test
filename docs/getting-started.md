# Getting Started

This guide walks you through installing Trace2Test, recording your first trace, and converting it into a test.

## Prerequisites

- Python 3.10+ or Node.js 18+
- An OpenAI API key (for the MVP; other providers coming soon)

## Installation

### Python

```bash
pip install trace2test
```

### TypeScript/Node

```bash
npm install trace2test
# or
pnpm add trace2test
# or
yarn add trace2test
```

## Step 1: Instrument Your Agent

Trace2Test wraps your LLM client to capture requests, responses, tool calls, and timing without changing your application logic.

### Python Example

```python
import os
from trace2test import instrument, Trace2Test
from openai import OpenAI

# Initialize Trace2Test (uses SQLite by default)
t2t = Trace2Test()

# Wrap the OpenAI client
client = instrument(OpenAI(), trace2test=t2t)

# Your agent code runs exactly as before
def run_agent(user_query: str):
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a helpful travel assistant."},
            {"role": "user", "content": user_query},
        ],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "search_flights",
                    "description": "Search for flights between two cities",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "origin": {"type": "string"},
                            "destination": {"type": "string"},
                            "date": {"type": "string", "format": "date"},
                        },
                        "required": ["origin", "destination", "date"],
                    },
                },
            }
        ],
    )
    return response

# Run the agent
result = run_agent("Find me a flight from NYC to Tokyo on March 15th")
print(f"Trace ID: {t2t.current_trace_id}")
```

### TypeScript Example

```typescript
import { Trace2Test, instrument } from 'trace2test';
import OpenAI from 'openai';

// Initialize Trace2Test
const t2t = new Trace2Test();

// Wrap the OpenAI client
const client = instrument(new OpenAI(), { trace2test: t2t });

async function runAgent(userQuery: string) {
  const response = await client.chat.completions.create({
    model: 'gpt-4',
    messages: [
      { role: 'system', content: 'You are a helpful travel assistant.' },
      { role: 'user', content: userQuery },
    ],
    tools: [
      {
        type: 'function',
        function: {
          name: 'search_flights',
          description: 'Search for flights between two cities',
          parameters: {
            type: 'object',
            properties: {
              origin: { type: 'string' },
              destination: { type: 'string' },
              date: { type: 'string', format: 'date' },
            },
            required: ['origin', 'destination', 'date'],
          },
        },
      },
    ],
  });
  
  return response;
}

// Run the agent
const result = await runAgent('Find me a flight from NYC to Tokyo on March 15th');
console.log(`Trace ID: ${t2t.currentTraceId}`);
```

## Step 2: View the Trace

Start the local dashboard to explore your recorded traces:

```bash
trace2test dashboard
```

This opens `http://localhost:3000` with:

- **Traces list**: All recorded agent runs with timestamps and metadata
- **Trace detail**: Timeline view of spans (LLM calls, tool calls, etc.)
- **Span inspector**: Drill into inputs, outputs, tokens, cost, and latency

## Step 3: Convert Trace to Test

Once you have a trace that represents correct behavior, convert it to a test:

### Via Dashboard

1. Open the trace detail view
2. Click **"Convert to Test"**
3. Name the test and select assertion types
4. Save

### Via CLI

```bash
# List recent traces
trace2test traces list

# Convert a specific trace
trace2test convert abc123 --name "flight-search-baseline" --assertions schema,tool_called
```

## Step 4: Run Tests

Execute your test suite locally:

```bash
trace2test run tests/
```

Output:
```
Running 3 test cases...

✓ flight-search-baseline          (1.2s, $0.003)
✓ hotel-booking-with-preferences  (2.1s, $0.005)
✗ multi-city-itinerary            (3.4s, $0.008)
  └─ Assertion failed: tool_called("search_hotels") - tool was not invoked

Results: 2/3 passed (66.7%)
Total cost: $0.016
Total time: 6.7s

Report written to: report.html
Results written to: results.json
```

## Step 5: Add to CI

Add Trace2Test to your CI pipeline to catch regressions:

```yaml
# .github/workflows/agent-tests.yml
name: Agent Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install trace2test
      
      - name: Run agent tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: trace2test run tests/ --output results.json
      
      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: trace2test-report
          path: |
            report.html
            results.json
```

## Next Steps

- [Trace Schema](trace-schema.md): Understand the span and artifact format
- [Assertions](assertions.md): Learn about all assertion types
- [CLI Reference](cli.md): Full command documentation
- [CI Integration](ci-integration.md): Advanced CI/CD patterns

## Troubleshooting

### Traces not appearing

1. Ensure the `Trace2Test` instance is initialized before the client is used
2. Check that the SQLite database path is writable
3. Run with `TRACE2TEST_DEBUG=1` for verbose logging

### High latency overhead

The SDK adds minimal overhead (<5ms per call). If you see higher numbers:

1. Ensure you're not running the dashboard and tests simultaneously on the same database
2. Consider using async ingestion: `Trace2Test(async_ingest=True)`

### Missing tool calls

Tool calls are captured when the OpenAI SDK returns them in the response. Ensure:

1. Your `tools` parameter is correctly formatted
2. The model actually invoked the tool (check the raw response)
