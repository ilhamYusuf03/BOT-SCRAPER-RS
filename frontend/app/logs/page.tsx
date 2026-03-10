"use client";

import { useState, useEffect, useRef } from "react";
import { botApi, LogEntry } from "@/lib/api";

type Level = "all" | "info" | "success" | "warning" | "error";

export default function LogsPage() {
  const [logs, setLogs]       = useState<LogEntry[]>([]);
  const [total, setTotal]     = useState(0);
  const [filter, setFilter]   = useState<Level>("all");
  const [search, setSearch]   = useState("");
  const [paused, setPaused]   = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);

  // Load existing logs
  useEffect(() => {
    botApi.logs(300)
      .then((r) => { setLogs(r.logs); setTotal(r.total); setLoading(false); })
      .catch(() => { setError("API tidak dapat diakses."); setLoading(false); });
  }, []);

  // SSE stream for new logs
  useEffect(() => {
    if (paused) return;
    const unsub = botApi.streamLogs((entry) => {
      setLogs((prev) => [entry, ...prev].slice(0, 500));
      setTotal((t) => t + 1);
    });
    return unsub;
  }, [paused]);

  const handleClear = async () => {
    await botApi.clearLogs();
    setLogs([]);
    setTotal(0);
  };

  const filtered = logs.filter((l) => {
    const matchLevel  = filter === "all" || l.type === filter;
    const matchSearch = l.msg.toLowerCase().includes(search.toLowerCase());
    return matchLevel && matchSearch;
  });

  const counts = {
    all:     logs.length,
    success: logs.filter(l => l.type === "success").length,
    info:    logs.filter(l => l.type === "info").length,
    warning: logs.filter(l => l.type === "warning").length,
    error:   logs.filter(l => l.type === "error").length,
  };

  return (
    <div style={{ maxWidth: "1100px", animation: "fadeInUp 0.4s ease" }}>
      <div style={{ marginBottom: "24px" }}>
        <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.15em", marginBottom: "6px" }}>SYSTEM / BOT LOGS</div>
        <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: "24px" }}>Log Monitor</h1>
        <p style={{ fontSize: "11px", color: "var(--text-secondary)", marginTop: "4px" }}>
          Real-time log dari proses bot — {total} entries
        </p>
      </div>

      {error && (
        <div style={{ marginBottom: "16px", padding: "10px 14px", background: "#ff335510", border: "1px solid #ff335530", borderRadius: "6px", fontSize: "11px", color: "var(--accent-danger)" }}>
          ⚠️ {error}
        </div>
      )}

      {/* Controls */}
      <div className="card" style={{ padding: "14px 16px", marginBottom: "14px" }}>
        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          <div style={{ position: "relative", flex: 1, minWidth: "200px" }}>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" strokeWidth="2"
              style={{ position: "absolute", left: "10px", top: "50%", transform: "translateY(-50%)" }}>
              <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search logs..."
              style={{ width: "100%", padding: "7px 10px 7px 30px", background: "var(--bg-primary)", border: "1px solid var(--border)", borderRadius: "5px", color: "var(--text-primary)", fontSize: "11px", fontFamily: "'JetBrains Mono', monospace", outline: "none" }} />
          </div>

          <button onClick={() => setPaused(p => !p)}
            style={{ padding: "7px 14px", fontSize: "10px", fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.08em", background: paused ? "var(--accent-dim)" : "var(--bg-primary)", color: paused ? "var(--accent)" : "var(--text-secondary)", border: `1px solid ${paused ? "#00ff8840" : "var(--border)"}`, borderRadius: "5px", cursor: "pointer" }}>
            {paused ? "▶ RESUME" : "⏸ PAUSE"}
          </button>

          <button onClick={handleClear}
            style={{ padding: "7px 14px", fontSize: "10px", fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.08em", background: "var(--bg-primary)", color: "var(--accent-danger)", border: "1px solid #ff335530", borderRadius: "5px", cursor: "pointer" }}>
            CLEAR
          </button>
        </div>

        {/* Filter tabs */}
        <div style={{ display: "flex", gap: "6px", marginTop: "12px", flexWrap: "wrap" }}>
          {(["all", "success", "info", "warning", "error"] as Level[]).map((f) => {
            const colors: Record<string, string> = { success: "var(--accent)", info: "var(--accent-secondary)", warning: "var(--accent-warning)", error: "var(--accent-danger)", all: "var(--text-primary)" };
            const bgs: Record<string, string>    = { success: "#00ff8815", info: "#0088ff15", warning: "#ffaa0015", error: "#ff335515", all: "var(--bg-card-hover)" };
            const borders: Record<string, string>= { success: "#00ff8840", info: "#0088ff40", warning: "#ffaa0040", error: "#ff335540", all: "var(--border-bright)" };
            const active = filter === f;
            return (
              <button key={f} onClick={() => setFilter(f)}
                style={{ padding: "5px 12px", fontSize: "9px", fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.1em", background: active ? bgs[f] : "transparent", color: active ? colors[f] : "var(--text-muted)", border: `1px solid ${active ? borders[f] : "transparent"}`, borderRadius: "4px", cursor: "pointer", textTransform: "uppercase" }}>
                {f} ({counts[f as keyof typeof counts] ?? 0})
              </button>
            );
          })}
        </div>
      </div>

      {/* Terminal */}
      <div className="card" style={{ overflow: "hidden" }}>
        <div style={{ padding: "10px 16px", borderBottom: "1px solid var(--border)", display: "flex", justifyContent: "space-between", alignItems: "center", background: "var(--bg-primary)" }}>
          <div style={{ display: "flex", gap: "6px" }}>
            <div style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#ff335580" }} />
            <div style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#ffaa0080" }} />
            <div style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#00ff8880" }} />
          </div>
          <span style={{ fontSize: "10px", color: "var(--text-muted)" }}>
            bot2_scraper.log — {filtered.length} results
          </span>
          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            {!paused && <div className="status-dot active" style={{ width: "6px", height: "6px" }} />}
            <span style={{ fontSize: "9px", color: paused ? "var(--text-muted)" : "var(--accent)" }}>
              {paused ? "PAUSED" : "LIVE"}
            </span>
          </div>
        </div>

        <div style={{ maxHeight: "560px", overflowY: "auto" }}>
          {loading ? (
            <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "11px" }}>Memuat logs...</div>
          ) : filtered.length === 0 ? (
            <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "11px" }}>
              {logs.length === 0 ? "Belum ada log | Jalankan bot dari halaman Overview." : "Tidak ada log yang cocok."}
            </div>
          ) : (
            filtered.map((log) => (
              <div key={log.id} className={`log-entry ${log.type}`}
                style={{ borderBottom: "1px solid var(--border)", padding: "9px 16px" }}>
                <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
                  <span style={{ color: "var(--text-muted)", fontSize: "10px", flexShrink: 0 }}>{log.time}</span>
                  <span className={`tag tag-${log.type === "success" ? "success" : log.type === "warning" ? "warning" : log.type === "error" ? "danger" : "info"}`}>
                    {log.type.toUpperCase()}
                  </span>
                  <span style={{ fontSize: "11px", color: "var(--text-secondary)", wordBreak: "break-word" }}>{log.msg}</span>
                </div>
              </div>
            ))
          )}
        </div>

        <div style={{ padding: "10px 16px", borderTop: "1px solid var(--border)", fontSize: "9px", color: "var(--text-muted)", display: "flex", justifyContent: "space-between" }}>
          <span>Menampilkan {filtered.length} dari {total} log entries</span>
          <span style={{ color: paused ? "var(--accent-warning)" : "var(--accent)" }}>{paused ? "STREAMING PAUSED" : " LIVE"}</span>
        </div>
      </div>
    </div>
  );
}