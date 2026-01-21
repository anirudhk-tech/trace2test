"use client";

import { useMemo, useState } from "react";

import type { Artifact, Span, TraceDetail } from "../lib/api";

function buildTree(spans: Span[]) {
  const byId = new Map(spans.map((s) => [s.id, s]));
  const children = new Map<string, Span[]>();

  for (const s of spans) {
    const parent = s.parent_span_id ?? null;
    if (!parent) continue;
    if (!children.has(parent)) children.set(parent, []);
    children.get(parent)!.push(s);
  }

  // Roots are spans without parent (or parent missing).
  const roots = spans.filter((s) => !s.parent_span_id || !byId.has(String(s.parent_span_id)));
  return { roots, children };
}

function SpanRow({
  span,
  depth,
  isSelected,
  onSelect,
}: {
  span: Span;
  depth: number;
  isSelected: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      onClick={onSelect}
      style={{
        width: "100%",
        textAlign: "left",
        background: isSelected ? "rgba(127,127,127,0.15)" : "transparent",
        border: "1px solid rgba(127,127,127,0.25)",
        borderRadius: 10,
        padding: 10,
        cursor: "pointer",
      }}
    >
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div className="row" style={{ gap: 8 }}>
          <span style={{ width: depth * 12 }} />
          <span className="badge">{span.type}</span>
          <span style={{ fontWeight: 700 }}>{span.name ?? span.id}</span>
        </div>
        <span className="muted" style={{ fontSize: 12 }}>
          {span.status ?? "—"}
        </span>
      </div>
      <div className="muted" style={{ fontSize: 12, marginTop: 6 }}>
        {new Date(span.start_time).toLocaleTimeString()}{" "}
        {span.end_time ? `→ ${new Date(span.end_time).toLocaleTimeString()}` : ""}
      </div>
    </button>
  );
}

function pretty(obj: unknown) {
  try {
    return JSON.stringify(obj, null, 2);
  } catch {
    return String(obj);
  }
}

export function TraceViewer({ detail }: { detail: TraceDetail }) {
  const { trace, spans, artifacts } = detail;
  const { roots, children } = useMemo(() => buildTree(spans), [spans]);

  const [selectedSpanId, setSelectedSpanId] = useState<string | null>(spans[0]?.id ?? null);

  const selectedSpan = spans.find((s) => s.id === selectedSpanId) ?? null;
  const spanArtifacts = useMemo(() => {
    if (!selectedSpanId) return [] as Artifact[];
    return artifacts.filter((a) => a.span_id === selectedSpanId);
  }, [artifacts, selectedSpanId]);

  const renderSpan = (span: Span, depth: number) => {
    const kids = children.get(span.id) ?? [];
    return (
      <div key={span.id} className="stack" style={{ gap: 8 }}>
        <SpanRow
          span={span}
          depth={depth}
          isSelected={span.id === selectedSpanId}
          onSelect={() => setSelectedSpanId(span.id)}
        />
        {kids.map((k) => renderSpan(k, depth + 1))}
      </div>
    );
  };

  return (
    <div className="stack">
      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div className="stack" style={{ gap: 4 }}>
            <div style={{ fontSize: 18, fontWeight: 700 }}>{trace.name ?? trace.id}</div>
            <div className="muted" style={{ fontSize: 12 }}>
              {new Date(trace.created_at).toLocaleString()}
            </div>
          </div>
          <a className="badge" href="/" style={{ whiteSpace: "nowrap" }}>
            Back to list
          </a>
        </div>
      </div>

      <div className="grid2">
        <div className="card">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div style={{ fontWeight: 700 }}>Timeline</div>
            <span className="muted" style={{ fontSize: 12 }}>
              {spans.length} spans
            </span>
          </div>
          <div style={{ height: 12 }} />
          <div className="stack">{roots.map((s) => renderSpan(s, 0))}</div>
        </div>

        <div className="card">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div style={{ fontWeight: 700 }}>Span detail</div>
            <span className="muted" style={{ fontSize: 12 }}>
              {selectedSpan ? selectedSpan.type : "—"}
            </span>
          </div>

          {selectedSpan ? (
            <div className="stack" style={{ marginTop: 12 }}>
              <div className="stack" style={{ gap: 6 }}>
                <div className="muted" style={{ fontSize: 12 }}>
                  Span ID
                </div>
                <div style={{ fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace" }}>
                  {selectedSpan.id}
                </div>
              </div>

              <div className="stack" style={{ gap: 6 }}>
                <div className="muted" style={{ fontSize: 12 }}>
                  Attributes
                </div>
                <pre>{pretty(selectedSpan.attributes_json ?? {})}</pre>
              </div>

              <div className="stack" style={{ gap: 6 }}>
                <div className="muted" style={{ fontSize: 12 }}>
                  Artifacts ({spanArtifacts.length})
                </div>
                {spanArtifacts.length === 0 ? (
                  <div className="muted" style={{ fontSize: 13 }}>
                    No artifacts attached to this span.
                  </div>
                ) : (
                  <div className="stack">
                    {spanArtifacts.map((a) => (
                      <div key={a.id} className="card" style={{ padding: 12 }}>
                        <div className="row" style={{ justifyContent: "space-between" }}>
                          <span className="badge">{a.kind}</span>
                          <span className="muted" style={{ fontSize: 12 }}>
                            {a.id}
                          </span>
                        </div>
                        <div style={{ height: 8 }} />
                        <pre>{pretty(a.content_json ?? a.content_text ?? {})}</pre>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="muted" style={{ fontSize: 13, marginTop: 12 }}>
              Select a span to inspect its artifacts.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

