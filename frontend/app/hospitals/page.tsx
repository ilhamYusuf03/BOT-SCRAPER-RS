"use client";

import { useState, useEffect } from "react";
import { botApi, Hospital } from "@/lib/api";

const STATUS_STYLE: Record<string, { label: string; color: string; bg: string; border: string }> = {
  OK:            { label: "OK",       color: "var(--accent)",           bg: "#00ff8815", border: "#00ff8830" },
  scraping:      { label: "SCRAPING", color: "var(--accent-warning)",   bg: "#ffaa0015", border: "#ffaa0030" },
  pending:       { label: "PENDING",  color: "var(--text-muted)",       bg: "transparent", border: "var(--border)" },
  NOT_FOUND:     { label: "NOT FOUND",color: "var(--accent-secondary)", bg: "#0088ff15", border: "#0088ff30" },
  CAPTCHA_FAILED:{ label: "CAPTCHA",  color: "var(--accent-warning)",   bg: "#ffaa0015", border: "#ffaa0030" },
  ERROR:         { label: "ERROR",    color: "var(--accent-danger)",    bg: "#ff335515", border: "#ff335530" },
};

function getStyle(status: string) {
  return STATUS_STYLE[status] || STATUS_STYLE["ERROR"];
}

export default function HospitalsPage() {
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [total, setTotal]         = useState(0);
  const [loading, setLoading]     = useState(true);
  const [error, setError]         = useState<string | null>(null);
  const [search, setSearch]       = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  const fetchData = async () => {
    try {
      const res = await botApi.hospitals();
      setHospitals(res.hospitals);
      setTotal(res.total);
      setError(null);
    } catch (e: any) {
      setError("Tidak bisa konek ke API. Pastikan backend berjalan.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Auto refresh tiap 5 detik saat bot mungkin running
    const id = setInterval(fetchData, 5000);
    return () => clearInterval(id);
  }, []);

  const filtered = hospitals.filter((h) => {
    const matchSearch = h.nama_rs.toLowerCase().includes(search.toLowerCase());
    const matchStatus = statusFilter === "all" || h.status === statusFilter;
    return matchSearch && matchStatus;
  });

  const counts = {
    all: hospitals.length,
    OK: hospitals.filter(h => h.status === "OK").length,
    scraping: hospitals.filter(h => h.status === "scraping").length,
    pending: hospitals.filter(h => h.status === "pending").length,
    NOT_FOUND: hospitals.filter(h => h.status === "NOT_FOUND").length,
    ERROR: hospitals.filter(h => h.status === "ERROR" || h.status === "CAPTCHA_FAILED").length,
  };

  return (
    <div style={{ maxWidth: "1100px", animation: "fadeInUp 0.4s ease" }}>
      <div style={{ marginBottom: "24px" }}>
        <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.15em", marginBottom: "6px" }}>
          SYSTEM / HOSPITALS
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
          <div>
            <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: "24px" }}>Hospital List</h1>
            <p style={{ fontSize: "11px", color: "var(--text-secondary)", marginTop: "4px" }}>
              {total} RS dari hospitals.csv
            </p>
          </div>
          <button onClick={fetchData} style={{ padding: "6px 12px", fontSize: "9px", background: "var(--bg-card)", color: "var(--text-secondary)", border: "1px solid var(--border)", borderRadius: "5px", cursor: "pointer", fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.08em" }}>
            ↻ REFRESH
          </button>
        </div>
      </div>

      {error && (
        <div style={{ marginBottom: "16px", padding: "10px 14px", background: "#ff335510", border: "1px solid #ff335530", borderRadius: "6px", fontSize: "11px", color: "var(--accent-danger)" }}>
          ⚠️ {error}
        </div>
      )}

      {/* Stats */}
      <div style={{ display: "flex", gap: "10px", marginBottom: "16px", flexWrap: "wrap" }}>
        {Object.entries(counts).filter(([k]) => k !== "all").map(([key, val]) => {
          const s = getStyle(key);
          return (
            <div key={key} className="card" style={{ padding: "12px 16px", flex: 1, minWidth: "80px", borderLeft: `3px solid ${s.color}`, cursor: "pointer" }}
              onClick={() => setStatusFilter(statusFilter === key ? "all" : key)}>
              <div style={{ fontSize: "20px", fontWeight: 700, color: s.color }}>{val}</div>
              <div style={{ fontSize: "9px", color: "var(--text-muted)", marginTop: "2px", letterSpacing: "0.1em" }}>{s.label}</div>
            </div>
          );
        })}
      </div>

      {/* Search + Filter */}
      <div className="card" style={{ padding: "12px 16px", marginBottom: "12px", display: "flex", gap: "10px", alignItems: "center" }}>
        <div style={{ position: "relative", flex: 1 }}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" strokeWidth="2"
            style={{ position: "absolute", left: "10px", top: "50%", transform: "translateY(-50%)" }}>
            <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Cari nama RS..."
            style={{ width: "100%", padding: "7px 10px 7px 30px", background: "var(--bg-primary)", border: "1px solid var(--border)", borderRadius: "5px", color: "var(--text-primary)", fontSize: "11px", fontFamily: "'JetBrains Mono', monospace", outline: "none" }} />
        </div>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}
          style={{ padding: "7px 12px", background: "var(--bg-primary)", border: "1px solid var(--border)", borderRadius: "5px", color: "var(--text-secondary)", fontSize: "11px", fontFamily: "'JetBrains Mono', monospace", cursor: "pointer", outline: "none" }}>
          <option value="all">SEMUA ({counts.all})</option>
          <option value="OK">OK ({counts.OK})</option>
          <option value="scraping">SCRAPING ({counts.scraping})</option>
          <option value="pending">PENDING ({counts.pending})</option>
          <option value="NOT_FOUND">NOT FOUND ({counts.NOT_FOUND})</option>
          <option value="ERROR">ERROR ({counts.ERROR})</option>
        </select>
      </div>

      {/* Table */}
      <div className="card" style={{ overflow: "hidden" }}>
        {loading ? (
          <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "11px" }}>
            Memuat data dari hospitals.csv...
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "11px" }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--border)", background: "var(--bg-primary)" }}>
                  {["#", "NAMA RS", "STATUS"].map((h) => (
                    <th key={h} style={{ padding: "10px 16px", textAlign: "left", fontSize: "9px", color: "var(--text-muted)", letterSpacing: "0.12em", fontWeight: 600 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((h, i) => {
                  const s = getStyle(h.status);
                  return (
                    <tr key={i} style={{ borderBottom: "1px solid var(--border)", transition: "background 0.15s" }}
                      onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-card-hover)")}
                      onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}>
                      <td style={{ padding: "10px 16px", color: "var(--text-muted)" }}>{String(i + 1).padStart(3, "0")}</td>
                      <td style={{ padding: "10px 16px", color: "var(--text-primary)", fontWeight: 500 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                          {h.status === "scraping" && <div className="status-dot active" style={{ width: "6px", height: "6px" }} />}
                          {h.nama_rs}
                        </div>
                      </td>
                      <td style={{ padding: "10px 16px" }}>
                        <span style={{ fontSize: "9px", padding: "3px 8px", borderRadius: "3px", background: s.bg, color: s.color, border: `1px solid ${s.border}`, letterSpacing: "0.08em" }}>
                          {s.label}
                        </span>
                      </td>
                    </tr>
                  );
                })}
                {filtered.length === 0 && (
                  <tr><td colSpan={3} style={{ padding: "30px", textAlign: "center", color: "var(--text-muted)", fontSize: "11px" }}>Tidak ada data.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        )}
        <div style={{ padding: "10px 16px", borderTop: "1px solid var(--border)", fontSize: "9px", color: "var(--text-muted)", display: "flex", justifyContent: "space-between" }}>
          <span>Menampilkan {filtered.length} dari {total} RS</span>
          <span style={{ color: "var(--accent-secondary)" }}>Auto-refresh tiap 5s</span>
        </div>
      </div>
    </div>
  );
}