"use client";

import { useState, useEffect } from "react";
import { useBotStatus } from "@/hooks/useBotStatus";
import { botApi } from "@/lib/api";

function formatRuntime(s: number | null) {
  if (!s) return "—";
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (h > 0) return `${h}h ${m}m ${sec}s`;
  if (m > 0) return `${m}m ${sec}s`;
  return `${sec}s`;
}

function Toggle({ value, onChange }: { value: boolean; onChange: () => void }) {
  return (
    <div onClick={onChange} style={{ width: "36px", height: "20px", background: value ? "var(--accent-dim)" : "var(--bg-primary)", border: `1px solid ${value ? "#00ff8840" : "var(--border)"}`, borderRadius: "10px", cursor: "pointer", position: "relative", transition: "all 0.2s", flexShrink: 0 }}>
      <div style={{ width: "14px", height: "14px", borderRadius: "50%", background: value ? "var(--accent)" : "var(--text-muted)", position: "absolute", top: "2px", left: value ? "18px" : "2px", transition: "all 0.2s", boxShadow: value ? "0 0 5px var(--accent)" : "none" }} />
    </div>
  );
}

export default function BotControl() {
  const { status, logs, error, loading, start, stop, kill, clearLogs } = useBotStatus();

  const [csvFiles, setCsvFiles] = useState<string[]>([]);
  const [txtFiles, setTxtFiles] = useState<string[]>([]);
  const [config, setConfig] = useState({
    input: "hospitals.csv",
    output: "output.csv",
    workers: 3,
    delay_min: 0.5,
    delay_max: 1.2,
    no_coords: false,
    visible: false,
    resume: false,
    proxies: null as string | null,
    retry: false,
    restart_every: 15,
  });

  useEffect(() => {
    botApi.files().then((f) => { setCsvFiles(f.csv); setTxtFiles(f.txt); }).catch(() => {});
  }, []);

  const UploadFile = async (e: any) => {
  const file = e.target.files?.[0];
  if (!file) return;

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("http://127.0.0.1:8000/upload-csv", {
      method: "POST",
      body: formData,
    });

    const data = await res.json();

    if (data.filename) {
      alert("CSV uploaded: " + data.filename);

      // refresh list csv
      const f = await botApi.files();
      setCsvFiles(f.csv);
    } else {
      alert("Upload gagal");
    }
  } catch {
    alert("Upload error");
  }
};

  // ✅ FIX: pakai status.running (boolean dari api.py)
  const isRunning = status.running === true;

  const statusColor = isRunning ? "var(--accent)" : "var(--text-muted)";
  const statusLabel = isRunning ? "RUNNING" : "INACTIVE";

  const handleStart = () => start({ ...config, proxies: config.proxies || undefined });

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px" }}>

      {/* Status */}
      <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        <div className="card" style={{ padding: "18px 20px", borderLeft: `3px solid ${statusColor}` }}>
          <div style={{ fontSize: "9px", color: "white", letterSpacing: "0.12em", marginBottom: "10px" }}>BOT STATUS</div>
          <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "12px" }}>
            {isRunning && <div className="status-dot active" />}
            <span style={{ fontSize: "20px", fontWeight: 700, color: statusColor, fontFamily: "'Syne', sans-serif" }}>
              {statusLabel}
            </span>
            {status.pid && <span style={{ fontSize: "10px", color: "var(--text-muted)" }}>PID: {status.pid}</span>}
          </div>

          <div style={{ marginBottom: "12px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "10px", color: "var(--text-muted)", marginBottom: "6px" }}>
              <span>{status.scraped} / {status.total_input || "—"} RS</span>
              <span>{status.progress}%</span>
            </div>
            <div className="progress-bar" style={{ height: "5px" }}>
              <div className="progress-fill" style={{ width: `${status.progress}%` }} />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
            {[
              { label: "RUNTIME", value: formatRuntime(status.runtime) },
              { label: "LOG ENTRIES", value: status.log_count },
            ].map((m) => (
              <div key={m.label} style={{ background: "var(--bg-primary)", padding: "8px 10px", borderRadius: "5px", border: "1px solid var(--border)" }}>
                <div style={{ fontSize: "8px", color: "green", letterSpacing: "0.1em" }}>{m.label}</div>
                <div style={{ fontSize: "14px", fontWeight: 600, color: "var(--text-primary)", marginTop: "2px" }}>{m.value}</div>
              </div>
            ))}
          </div>

          {error && (
            <div style={{ marginTop: "10px", padding: "8px 10px", background: "#ff335510", border: "1px solid #ff335530", borderRadius: "5px", fontSize: "10px", color: "var(--accent-danger)" }}>
              ⚠️ {error}
            </div>
          )}
        </div>

        {/* Buttons */}
        <div style={{ display: "flex", gap: "8px" }}>
          <button
            onClick={handleStart}
            disabled={isRunning || loading}
            style={{ flex: 1, padding: "12px", background: isRunning ? "var(--bg-card)" : "var(--accent)", color: isRunning ? "var(--text-muted)" : "var(--bg-primary)", border: isRunning ? "1px solid var(--border)" : "none", borderRadius: "6px", fontSize: "12px", fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.08em", cursor: isRunning ? "not-allowed" : "pointer" }}
          >
            {loading ? "..." : "▶ START BOT"}
          </button>
          <button
            onClick={stop}
            disabled={!isRunning || loading}
            style={{ flex: 1, padding: "12px", background: !isRunning ? "var(--bg-card)" : "#ffaa0015", color: !isRunning ? "var(--text-muted)" : "var(--accent-warning)", border: `1px solid ${!isRunning ? "var(--border)" : "#ffaa0040"}`, borderRadius: "6px", fontSize: "12px", fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.08em", cursor: !isRunning ? "not-allowed" : "pointer" }}
          >
            ⏹ STOP
          </button>
          <button
            onClick={() => { if (confirm("Force kill bot?")) kill(); }}
            disabled={!isRunning || loading}
            title="Force kill"
            style={{ padding: "12px 14px", background: !isRunning ? "var(--bg-card)" : "#ff335510", color: !isRunning ? "var(--text-muted)" : "var(--accent-danger)", border: `1px solid ${!isRunning ? "var(--border)" : "#ff335530"}`, borderRadius: "6px", fontSize: "14px", cursor: !isRunning ? "not-allowed" : "pointer" }}
          >
            💀
          </button>
        </div>
      </div>

      {/* Config */}
      <div className="card" style={{ padding: "18px 20px", overflowY: "auto", maxHeight: "420px" }}>
        <div style={{ fontSize: "10px", color: "", letterSpacing: "0.12em", marginBottom: "14px" }}>KONFIGURASI</div>

        <div style={{ marginBottom: "12px" }}>
          <label style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.1em", display: "block", marginBottom: "4px" }}>INPUT FILE</label>
          <select value={config.input} onChange={(e) => setConfig({ ...config, input: e.target.value })} disabled={isRunning}
            style={{ width: "100%", padding: "7px 10px", background: "var(--bg-primary)", border: "1px solid var(--border)", borderRadius: "5px", color: "var(--text-primary)", fontSize: "11px", fontFamily: "'JetBrains Mono', monospace", outline: "none" }}>
            {csvFiles.length > 0 ? csvFiles.map((f) => <option key={f} value={f}>{f}</option>) : <option value="hospitals.csv">hospitals.csv</option>}
          </select>
          <div style={{ marginTop: "6px" }}>
        <input
            type="file"
            accept=".csv"
            disabled={isRunning}
            onChange={UploadFile}
            style={{
          width: "100%",
          fontSize: "10px",
          color: "var(--text-muted)"
        }}
         />
      </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "8px", marginBottom: "12px" }}>
          {[
            { label: "WORKERS", key: "workers", value: config.workers, step: 1, min: 1 },
            { label: "DELAY MIN", key: "delay_min", value: config.delay_min, step: 0.1, min: 0 },
            { label: "DELAY MAX", key: "delay_max", value: config.delay_max, step: 0.1, min: 0 },
          ].map((f) => (
            <div key={f.key}>
              <label style={{ fontSize: "9px", color: "var(--text-muted)", letterSpacing: "0.1em", display: "block", marginBottom: "4px" }}>{f.label}</label>
              <input type="number" value={f.value} step={f.step} min={f.min} disabled={isRunning}
                onChange={(e) => setConfig({ ...config, [f.key]: parseFloat(e.target.value) })}
                style={{ width: "100%", padding: "7px 8px", background: "var(--bg-primary)", border: "1px solid var(--border)", borderRadius: "5px", color: "var(--text-primary)", fontSize: "11px", fontFamily: "'JetBrains Mono', monospace", outline: "none" }} />
            </div>
          ))}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          {[
            { label: "Skip koordinat", key: "no_coords" },
            { label: "Resume data sebelumnya", key: "resume" },
            { label: "Retry data incomplete", key: "retry" },
            { label: "Browser visible (debug mode)", key: "visible" },
          ].map((t) => (
            <div key={t.key} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: "10.5px", color: "green" }}>{t.label}</span>
              <Toggle value={config[t.key as keyof typeof config] as boolean} onChange={() => !isRunning && setConfig({ ...config, [t.key]: !config[t.key as keyof typeof config] })} />
            </div>
          ))}
        </div>
      </div>

      {/* Live Logs */}
      <div className="card" style={{ gridColumn: "1 / -1", overflow: "hidden" }}>
        <div style={{ padding: "12px 16px", borderBottom: "1px solid var(--border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <span style={{ fontSize: "12px",color: "red", fontWeight: 600, letterSpacing: "0.08em" }}>LIVE LOG</span>
            {isRunning && <div className="status-dot active" style={{ width: "6px", height: "6px" }} />}
          </div>
          <button onClick={clearLogs} style={{ fontSize: "9px", padding: "4px 10px", background: "transparent", color: "var(--accent-danger)", border: "1px solid #ff335530", borderRadius: "4px", cursor: "pointer", fontFamily: "'JetBrains Mono', monospace" }}>
            CLEAR
          </button>
        </div>
        <div style={{ maxHeight: "280px", overflowY: "auto" }}>
          {logs.length === 0 ? (
            <div style={{ padding: "30px", textAlign: "center", color: "grey", fontSize: "11px" }}>
              Belum ada log. Start bot untuk mulai.
            </div>
          ) : logs.map((log) => (
            <div key={log.id} className={`log-entry ${log.type}`} style={{ display: "flex", gap: "10px", alignItems: "flex-start", borderBottom: "1px solid var(--border)" }}>
              <span style={{ color: "var(--text-muted)", fontSize: "10px", flexShrink: 0 }}>{log.time}</span>
              <span className={`tag tag-${log.type === "success" ? "success" : log.type === "warning" ? "warning" : log.type === "error" ? "danger" : "info"}`} style={{ flexShrink: 0 }}>
                {log.type.toUpperCase()}
              </span>
              <span style={{ fontSize: "11px", color: "var(--text-secondary)", wordBreak: "break-word" }}>{log.msg}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}