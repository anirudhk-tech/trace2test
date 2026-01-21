import "./globals.css";

export const metadata = {
  title: "Trace2Test Dashboard",
  description: "Local dashboard for exploring agent traces",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="container">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div className="row">
              <a href="/">
                <strong>Trace2Test</strong>
              </a>
              <span className="muted">Dashboard</span>
            </div>
            <span className="muted" style={{ fontSize: 12 }}>
              Local-first
            </span>
          </div>
          <div style={{ height: 16 }} />
          {children}
        </div>
      </body>
    </html>
  );
}

