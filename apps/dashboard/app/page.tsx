import { fetchTraces } from "../lib/api";

export default async function HomePage() {
  const { traces } = await fetchTraces({ limit: 50 });

  return (
    <div className="stack">
      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div>
            <div style={{ fontSize: 18, fontWeight: 700 }}>Traces</div>
            <div className="muted" style={{ fontSize: 13 }}>
              Recent agent runs recorded locally
            </div>
          </div>
          <a className="badge" href="http://localhost:4318/healthz" target="_blank" rel="noreferrer">
            API health
          </a>
        </div>
      </div>

      {traces.length === 0 ? (
        <div className="card">
          <div style={{ fontWeight: 600 }}>No traces yet</div>
          <div className="muted" style={{ fontSize: 13 }}>
            Run one of the examples to record your first trace.
          </div>
        </div>
      ) : (
        <div className="stack">
          {traces.map((t) => (
            <a key={t.id} className="card" href={`/traces/${t.id}`}>
              <div className="row" style={{ justifyContent: "space-between" }}>
                <div className="stack" style={{ gap: 6 }}>
                  <div style={{ fontWeight: 700 }}>{t.name ?? t.id}</div>
                  <div className="muted" style={{ fontSize: 12 }}>
                    {new Date(t.created_at).toLocaleString()}
                  </div>
                </div>
                <span className="badge">Open</span>
              </div>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}

