export type JsonValue =
  | null
  | boolean
  | number
  | string
  | JsonValue[]
  | { [key: string]: JsonValue };

export type Redactor = (value: unknown) => unknown;

const identity: Redactor = (v) => v;

export type IngestClientOptions = {
  apiBaseUrl?: string;
  redactor?: Redactor;
};

export class IngestClient {
  apiBaseUrl: string;
  redactor: Redactor;

  constructor(opts: IngestClientOptions = {}) {
    this.apiBaseUrl = opts.apiBaseUrl ?? "http://localhost:4318";
    this.redactor = opts.redactor ?? identity;
  }

  async createTrace(payload: Record<string, unknown> = {}) {
    const r = await fetch(`${this.apiBaseUrl}/v1/traces`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!r.ok) throw new Error(`createTrace failed: ${r.status} ${await r.text()}`);
    return (await r.json()) as { id: string; created_at: string };
  }

  async appendSpan(span: Record<string, unknown>) {
    const r = await fetch(`${this.apiBaseUrl}/v1/spans`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ span }),
    });
    if (!r.ok) throw new Error(`appendSpan failed: ${r.status} ${await r.text()}`);
  }

  async attachArtifact(artifact: Record<string, unknown>) {
    const r = await fetch(`${this.apiBaseUrl}/v1/artifacts`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ artifact }),
    });
    if (!r.ok) throw new Error(`attachArtifact failed: ${r.status} ${await r.text()}`);
  }
}

export type TraceRun = {
  traceId: string;
  rootSpanId: string;
};

export async function startTraceRun(ingest: IngestClient, traceName?: string): Promise<TraceRun> {
  const trace = await ingest.createTrace(traceName ? { name: traceName } : {});
  const rootSpanId = crypto.randomUUID();
  await ingest.appendSpan({
    id: rootSpanId,
    trace_id: trace.id,
    type: "workflow",
    name: "agent_run",
    start_time: new Date().toISOString(),
    status: "ok",
    attributes_json: { sdk: "ts", provider: "openai" },
  });
  return { traceId: trace.id, rootSpanId };
}

