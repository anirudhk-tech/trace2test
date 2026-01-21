import type OpenAI from "openai";

import { IngestClient, startTraceRun, type Redactor } from "./ingest.js";

function safeJson(obj: unknown): unknown {
  // OpenAI SDK responses are plain objects; ensure we can JSON.stringify.
  try {
    JSON.stringify(obj);
    return obj;
  } catch {
    return { repr: String(obj) };
  }
}

export type InstrumentOpenAIOptions = {
  apiBaseUrl?: string;
  traceName?: string;
  redactor?: Redactor;
};

/**
 * Monkeypatch an OpenAI Node client to emit LLM spans/artifacts to the local API.
 *
 * Week-1 supported surface:
 * - client.chat.completions.create(...)
 */
export async function instrumentOpenAI(
  client: OpenAI,
  opts: InstrumentOpenAIOptions = {},
): Promise<OpenAI> {
  const ingest = new IngestClient({ apiBaseUrl: opts.apiBaseUrl, redactor: opts.redactor });
  const run = await startTraceRun(ingest, opts.traceName);

  // @ts-expect-error attach debug info
  client._trace2test_run = run;

  const origCreate = client.chat.completions.create.bind(client.chat.completions);

  // @ts-expect-error monkeypatch
  client.chat.completions.create = async (...args: any[]) => {
    const startIso = new Date().toISOString();
    const start = performance.now();
    const spanId = crypto.randomUUID();

    const params = args[0] ?? {};
    const model = params.model;
    let status: "ok" | "error" = "ok";
    let resp: any;

    try {
      resp = await origCreate(...args);
      return resp;
    } catch (e) {
      status = "error";
      resp = e;
      throw e;
    } finally {
      const endIso = new Date().toISOString();
      const latencyMs = Math.round(performance.now() - start);

      const usage = status === "ok" ? (resp?.usage ?? null) : null;

      await ingest.appendSpan({
        id: spanId,
        trace_id: run.traceId,
        parent_span_id: run.rootSpanId,
        type: "llm",
        name: "openai.chat.completions.create",
        start_time: startIso,
        end_time: endIso,
        status,
        attributes_json: {
          provider: "openai",
          model,
          latency_ms: latencyMs,
          usage,
        },
      });

      await ingest.attachArtifact({
        id: crypto.randomUUID(),
        trace_id: run.traceId,
        span_id: spanId,
        kind: "llm_request",
        content_json: ingest.redactor({ args, params }),
      });

      await ingest.attachArtifact({
        id: crypto.randomUUID(),
        trace_id: run.traceId,
        span_id: spanId,
        kind: "llm_response",
        content_json:
          status === "ok" ? ingest.redactor(safeJson(resp)) : { error: String(resp) },
      });
    }
  };

  return client;
}

