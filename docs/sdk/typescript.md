# TypeScript SDK

The Trace2Test TypeScript SDK instruments LLM clients to capture traces automatically.

## Installation

```bash
npm install trace2test
# or
pnpm add trace2test
# or
yarn add trace2test
```

**Requirements:**
- Node.js 18+
- Compatible with `openai@^4.0.0`

## Quick Start

```typescript
import { Trace2Test, instrument } from 'trace2test';
import OpenAI from 'openai';

// Initialize Trace2Test
const t2t = new Trace2Test();

// Wrap the OpenAI client
const client = instrument(new OpenAI(), { trace2test: t2t });

// Your code runs exactly as before
const response = await client.chat.completions.create({
  model: 'gpt-4',
  messages: [{ role: 'user', content: 'Hello!' }],
});

console.log(`Trace ID: ${t2t.currentTraceId}`);
```

## Configuration

```typescript
import { Trace2Test, instrument, RedactionConfig } from 'trace2test';

const t2t = new Trace2Test({
  // Database path (default: .trace2test/data.db)
  dbPath: '.trace2test/data.db',
  
  // API endpoint for external ingestion (optional)
  apiUrl: undefined,
  
  // Enable async ingestion for lower latency
  asyncIngest: false,
  
  // Auto-start a new trace on first instrumented call
  autoTrace: true,
  
  // Default tags for all traces
  defaultTags: ['production'],
  
  // Default metadata for all traces
  defaultMetadata: { environment: 'staging' },
});

const redaction: RedactionConfig = {
  patterns: [/sk-[a-zA-Z0-9]+/],
  fields: ['password', 'apiKey'],
  replacement: '[REDACTED]',
  useDefaults: true,
};

const client = instrument(new OpenAI(), {
  trace2test: t2t,
  redaction,
  captureBodies: true,
  captureStreaming: true,
});
```

## API Reference

### `Trace2Test`

```typescript
class Trace2Test {
  constructor(options?: Trace2TestOptions);
  
  // Current trace ID (if a trace is active)
  get currentTraceId(): string | null;
  
  // Start a new trace manually
  startTrace(options?: TraceOptions): string;
  
  // End the current trace
  endTrace(status?: 'completed' | 'failed'): void;
  
  // Run callback within a trace scope
  withTrace<T>(
    options: TraceOptions | null,
    callback: (traceId: string) => T | Promise<T>
  ): T | Promise<T>;
  
  // Add a custom span
  addSpan(options: SpanOptions): Span;
  
  // Run callback within a span scope
  withSpan<T>(
    options: SpanOptions,
    callback: (span: Span) => T | Promise<T>
  ): T | Promise<T>;
  
  // Record tool result manually
  recordToolResult(toolCallId: string, result: unknown): void;
}

interface Trace2TestOptions {
  dbPath?: string;
  apiUrl?: string;
  asyncIngest?: boolean;
  autoTrace?: boolean;
  defaultTags?: string[];
  defaultMetadata?: Record<string, unknown>;
}

interface TraceOptions {
  name?: string;
  tags?: string[];
  metadata?: Record<string, unknown>;
}

interface SpanOptions {
  type: 'llm' | 'tool' | 'retrieval' | 'workflow' | 'guardrail' | 'custom';
  name: string;
  attributes?: Record<string, unknown>;
}
```

### `instrument`

```typescript
function instrument<T extends OpenAI>(
  client: T,
  options?: InstrumentOptions
): T;

interface InstrumentOptions {
  trace2test?: Trace2Test;
  redaction?: RedactionConfig;
  captureBodies?: boolean;
  captureStreaming?: boolean;
}
```

## Usage Patterns

### Manual Trace Control

```typescript
const t2t = new Trace2Test({ autoTrace: false });
const client = instrument(new OpenAI(), { trace2test: t2t });

const traceId = t2t.startTrace({ name: 'my-agent-run', tags: ['test'] });

try {
  const response = await client.chat.completions.create({
    model: 'gpt-4',
    messages: [{ role: 'user', content: 'Plan a trip' }],
  });
  t2t.endTrace('completed');
} catch (e) {
  t2t.endTrace('failed');
  throw e;
}
```

### Callback Pattern

```typescript
const response = await t2t.withTrace(
  { name: 'booking-agent', tags: ['production'] },
  async (traceId) => {
    return client.chat.completions.create({
      model: 'gpt-4',
      messages: [{ role: 'user', content: 'Book a flight' }],
    });
  }
);
```

### Custom Spans

```typescript
await t2t.withTrace({ name: 'rag-agent' }, async () => {
  // Custom retrieval span
  const docs = await t2t.withSpan(
    { type: 'retrieval', name: 'vector_search' },
    async (span) => {
      const results = await vectorStore.search(query);
      span.setAttribute('docCount', results.length);
      span.addArtifact('retrieved_docs', results);
      return results;
    }
  );

  // LLM call is automatically captured
  return client.chat.completions.create({
    model: 'gpt-4',
    messages: [
      { role: 'system', content: `Context: ${JSON.stringify(docs)}` },
      { role: 'user', content: query },
    ],
  });
});
```

### Streaming

```typescript
await t2t.withTrace({ name: 'streaming-example' }, async () => {
  const stream = await client.chat.completions.create({
    model: 'gpt-4',
    messages: [{ role: 'user', content: 'Write a poem' }],
    stream: true,
  });

  for await (const chunk of stream) {
    const content = chunk.choices[0]?.delta?.content;
    if (content) process.stdout.write(content);
  }
  
  // Full response captured with timing metrics
});
```

### Express Middleware

```typescript
import express from 'express';
import { Trace2Test, instrument, trace2testMiddleware } from 'trace2test';

const app = express();
const t2t = new Trace2Test();
const client = instrument(new OpenAI(), { trace2test: t2t });

// Auto-create trace per request
app.use(trace2testMiddleware({ trace2test: t2t }));

app.post('/chat', async (req, res) => {
  const response = await client.chat.completions.create({
    model: 'gpt-4',
    messages: req.body.messages,
  });
  res.json({ response: response.choices[0].message.content });
});
```

## Error Handling

```typescript
await t2t.withTrace({ name: 'error-example' }, async () => {
  try {
    return await client.chat.completions.create({
      model: 'gpt-4',
      messages: [{ role: 'user', content: 'Hello!' }],
    });
  } catch (e) {
    // Error captured in span automatically
    throw e;
  }
});
```

## Best Practices

1. **Use `withTrace`/`withSpan`**: They ensure proper cleanup
2. **Name traces meaningfully**: Easier filtering in dashboard
3. **Tag by environment**: `production`, `staging`, `test`
4. **Enable redaction in production**: Prevent sensitive data leaks
5. **Use async ingestion for high-throughput**: `asyncIngest: true`
