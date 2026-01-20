# Python SDK

The Trace2Test Python SDK instruments LLM clients to capture traces automatically.

## Installation

```bash
pip install trace2test
```

**Requirements:**
- Python 3.10+
- Compatible with `openai>=1.0.0`

## Quick Start

```python
from trace2test import Trace2Test, instrument
from openai import OpenAI

# Initialize Trace2Test
t2t = Trace2Test()

# Wrap the OpenAI client
client = instrument(OpenAI(), trace2test=t2t)

# Your code runs exactly as before
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello!"}]
)

print(f"Trace ID: {t2t.current_trace_id}")
```

## Configuration

### Trace2Test Instance

```python
from trace2test import Trace2Test

t2t = Trace2Test(
    # Database path (default: .trace2test/data.db)
    db_path=".trace2test/data.db",
    
    # API endpoint for external ingestion (optional)
    api_url=None,
    
    # Enable async ingestion for lower latency
    async_ingest=False,
    
    # Auto-start a new trace on first instrumented call
    auto_trace=True,
    
    # Default tags for all traces
    default_tags=["production"],
    
    # Default metadata for all traces
    default_metadata={"environment": "staging"},
)
```

### Instrument Options

```python
from trace2test import instrument, RedactionConfig

client = instrument(
    OpenAI(),
    trace2test=t2t,
    
    # Redaction configuration
    redaction=RedactionConfig(
        patterns=[r"sk-[a-zA-Z0-9]+"],
        fields=["password", "api_key"],
        replacement="[REDACTED]"
    ),
    
    # Capture request/response bodies (default: True)
    capture_bodies=True,
    
    # Capture streaming chunks (default: True)
    capture_streaming=True,
)
```

## API Reference

### `Trace2Test`

The main entry point for trace management.

```python
class Trace2Test:
    def __init__(
        self,
        db_path: str = ".trace2test/data.db",
        api_url: str | None = None,
        async_ingest: bool = False,
        auto_trace: bool = True,
        default_tags: list[str] | None = None,
        default_metadata: dict | None = None,
    ): ...
    
    # Current trace ID (if a trace is active)
    @property
    def current_trace_id(self) -> str | None: ...
    
    # Start a new trace manually
    def start_trace(
        self,
        name: str | None = None,
        tags: list[str] | None = None,
        metadata: dict | None = None,
    ) -> str: ...
    
    # End the current trace
    def end_trace(self, status: str = "completed") -> None: ...
    
    # Context manager for trace scope
    @contextmanager
    def trace(
        self,
        name: str | None = None,
        tags: list[str] | None = None,
        metadata: dict | None = None,
    ) -> Generator[str, None, None]: ...
    
    # Add a custom span
    def add_span(
        self,
        type: str,
        name: str,
        attributes: dict | None = None,
    ) -> Span: ...
    
    # Context manager for custom span
    @contextmanager
    def span(
        self,
        type: str,
        name: str,
        attributes: dict | None = None,
    ) -> Generator[Span, None, None]: ...
```

### `instrument`

Wraps an LLM client to capture traces.

```python
def instrument(
    client: T,
    trace2test: Trace2Test | None = None,
    redaction: RedactionConfig | None = None,
    capture_bodies: bool = True,
    capture_streaming: bool = True,
) -> T: ...
```

### `RedactionConfig`

Configuration for sensitive data redaction.

```python
@dataclass
class RedactionConfig:
    # Regex patterns to redact
    patterns: list[str] = field(default_factory=list)
    
    # Field names to redact in JSON
    fields: list[str] = field(default_factory=list)
    
    # Replacement string
    replacement: str = "[REDACTED]"
    
    # Enable built-in patterns (API keys, emails, etc.)
    use_defaults: bool = True
```

## Usage Patterns

### Manual Trace Control

```python
from trace2test import Trace2Test, instrument
from openai import OpenAI

t2t = Trace2Test(auto_trace=False)
client = instrument(OpenAI(), trace2test=t2t)

# Explicit trace boundaries
trace_id = t2t.start_trace(name="my-agent-run", tags=["test"])

try:
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "Plan a trip"}]
    )
    t2t.end_trace(status="completed")
except Exception as e:
    t2t.end_trace(status="failed")
    raise
```

### Context Manager

```python
with t2t.trace(name="booking-agent", tags=["production"]) as trace_id:
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "Book a flight"}]
    )
    # Trace ends automatically
```

### Custom Spans

```python
with t2t.trace(name="rag-agent") as trace_id:
    # Custom retrieval span
    with t2t.span(type="retrieval", name="vector_search") as span:
        docs = vector_store.search(query)
        span.set_attribute("doc_count", len(docs))
        span.add_artifact("retrieved_docs", docs)
    
    # LLM call is automatically captured
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": f"Context: {docs}"},
            {"role": "user", "content": query}
        ]
    )
```

### Tool Calls

Tool calls are automatically captured as child spans:

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_flights",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {"type": "string"},
                    "destination": {"type": "string"},
                }
            }
        }
    }
]

response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Find flights to Tokyo"}],
    tools=tools
)

# Tool call captured as:
# - Span type: "tool"
# - Span name: "search_flights"
# - Artifacts: tool_args, tool_result (if you process the call)
```

### Processing Tool Results

```python
import json

response = client.chat.completions.create(
    model="gpt-4",
    messages=messages,
    tools=tools
)

if response.choices[0].message.tool_calls:
    for tool_call in response.choices[0].message.tool_calls:
        # Execute the tool
        args = json.loads(tool_call.function.arguments)
        result = execute_tool(tool_call.function.name, args)
        
        # Record the result (captured in trace)
        t2t.record_tool_result(
            tool_call_id=tool_call.id,
            result=result
        )
        
        # Continue the conversation
        messages.append(response.choices[0].message)
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result)
        })
```

### Async Support

```python
from openai import AsyncOpenAI
from trace2test import Trace2Test, instrument
import asyncio

t2t = Trace2Test()
client = instrument(AsyncOpenAI(), trace2test=t2t)

async def run_agent():
    async with t2t.trace(name="async-agent") as trace_id:
        response = await client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello!"}]
        )
        return response

asyncio.run(run_agent())
```

### Streaming

Streaming responses are captured with timing for each chunk:

```python
with t2t.trace(name="streaming-example"):
    stream = client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "Write a poem"}],
        stream=True
    )
    
    for chunk in stream:
        # Process chunk
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="")
    
    # Full response captured in trace with:
    # - Time to first token
    # - Total streaming duration
    # - Complete assembled response
```

## Framework Integration

### LangChain (Planned)

```python
from trace2test.integrations.langchain import Trace2TestCallbackHandler

handler = Trace2TestCallbackHandler(trace2test=t2t)

chain = LLMChain(llm=llm, prompt=prompt, callbacks=[handler])
chain.run("input")
```

### FastAPI

```python
from fastapi import FastAPI, Request
from trace2test import Trace2Test, instrument
from trace2test.middleware import Trace2TestMiddleware

app = FastAPI()
t2t = Trace2Test()

# Add middleware for automatic trace creation per request
app.add_middleware(Trace2TestMiddleware, trace2test=t2t)

client = instrument(OpenAI(), trace2test=t2t)

@app.post("/chat")
async def chat(request: Request):
    body = await request.json()
    response = client.chat.completions.create(
        model="gpt-4",
        messages=body["messages"]
    )
    return {"response": response.choices[0].message.content}
```

## Error Handling

Errors are captured in the trace:

```python
with t2t.trace(name="error-example"):
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": "Hello!"}]
        )
    except openai.RateLimitError as e:
        # Error captured in span with:
        # - status: "error"
        # - error.type: "openai.RateLimitError"
        # - error.message: str(e)
        raise
```

## Best Practices

1. **Use context managers**: They ensure traces/spans are properly closed
2. **Name traces meaningfully**: Use descriptive names for easier filtering
3. **Tag by environment**: Add `production`, `staging`, `test` tags
4. **Enable redaction in production**: Prevent sensitive data in traces
5. **Use async for high-throughput**: Enable `async_ingest=True` for lower latency
