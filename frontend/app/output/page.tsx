"use client";

import { useState, useEffect, useCallback } from "react";
import { botApi, OutputRow } from "@/lib/api";

export default function OutputPage() {
  const [data, setData]       = useState<OutputRow[]>([]);
  const [total, setTotal]     = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);
  const [search, setSearch]   = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  // Debounce search
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), 400);
    return () => clearTimeout(t);
  }, [search]);

  const fetchData = useCallback(async () => {
    try {
      const res = await botApi.output(200, 0, debouncedSearch);
      setData(res.data);
      setTotal(res.total);
      setError(null);
    } catch (e: any) {
      setError("Tidak bisa connect ke API. Pastikan backend berjalan.");
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch]);

  useEffect(() => {
    fetchData();
    // Refresh tiap 8 detik saat bot mungkin menulis data baru
    const id = setInterval(fetchData, 8000);
    return () => clearInterval(id);
  }, [fetchData]);

  const handleExport = () => {
    if (data.length === 0) return;
    const headers = Object.keys(data[0]);
    const csv = [
      headers.join(","),
      ...data.map((row) =>
        headers.map((h) => `"${(row[h as keyof OutputRow] || "").replace(/"/g, '""')}"`).join(",")
      ),
    ].join("\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href     = url;
    a.download = "output_scraper.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  // Stats dari data
  const stats = {
    total,
    withPhone:  data.filter(d => d.telepon).length,
    withCoords: data.filter(d => d.latitude && d.longitude).length,
    withRating: data.filter(d => d.rating).length,
  };

  return (
    <div style={{ maxWidth: "1200px", animation: "fadeInUp 0.4s ease" }}>
      <div style={{ marginBottom: "24px" }}>
        <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.15em", marginBottom: "6px" }}>SYSTEM / OUTPUT DATA</div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
          <div>
            <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: "24px" }}>Output Data</h1>
            <p style={{ fontSize: "11px", color: "var(--text-secondary)", marginTop: "4px" }}>
              Hasil scraping dari output.csv — live dari bot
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
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "12px", marginBottom: "16px" }}>
        {[
          { label: "TOTAL SCRAPED",  value: stats.total,      color: "var(--accent)" },
          { label: "ADA TELEPON",    value: stats.withPhone,  color: "var(--accent-secondary)" },
          { label: "ADA KOORDINAT",  value: stats.withCoords, color: "var(--accent-warning)" },
          { label: "ADA RATING",     value: stats.withRating, color: "var(--accent)" },
        ].map((s) => (
          <div key={s.label} className="card metric-card" style={{ padding: "14px 16px" }}>
            <div style={{ fontSize: "9px", color: "var(--text-muted)", letterSpacing: "0.1em" }}>{s.label}</div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: s.color, marginTop: "4px" }}>{s.value}</div>
          </div>
        ))}
      </div>

      {/* Controls */}
      <div className="card" style={{ padding: "12px 16px", marginBottom: "12px", display: "flex", gap: "10px", alignItems: "center" }}>
        <div style={{ position: "relative", flex: 1 }}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" strokeWidth="2"
            style={{ position: "absolute", left: "10px", top: "50%", transform: "translateY(-50%)" }}>
            <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Cari nama RS, alamat, atau provinsi..."
            style={{ width: "100%", padding: "7px 10px 7px 30px", background: "var(--bg-primary)", border: "1px solid var(--border)", borderRadius: "5px", color: "var(--text-primary)", fontSize: "11px", fontFamily: "'JetBrains Mono', monospace", outline: "none" }} />
        </div>
        <button onClick={handleExport} disabled={data.length === 0}
          style={{ padding: "7px 16px", fontSize: "10px", fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.08em", background: data.length > 0 ? "var(--accent-dim)" : "var(--bg-card)", color: data.length > 0 ? "var(--accent)" : "var(--text-muted)", border: `1px solid ${data.length > 0 ? "#00ff8840" : "var(--border)"}`, borderRadius: "5px", cursor: data.length > 0 ? "pointer" : "not-allowed", display: "flex", alignItems: "center", gap: "6px" }}>
          ↓ EXPORT CSV
        </button>
      </div>

      {/* Table */}
      <div className="card" style={{ overflow: "hidden" }}>
        {loading ? (
          <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "11px" }}>
            Memuat data dari output.csv...
          </div>
        ) : data.length === 0 ? (
          <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "11px" }}>
            {search ? "Tidak ada hasil pencarian." : "output.csv belum ada. Jalankan bot dulu."}
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "11px" }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--border)", background: "var(--bg-primary)" }}>
                  {["#", "NAMA RS", "ALAMAT", "TELEPON", "RATING", "PROVINSI", "KOORDINAT", "STATUS"].map((h) => (
                    <th key={h} style={{ padding: "10px 14px", textAlign: "left", fontSize: "9px", color: "var(--text-muted)", letterSpacing: "0.1em", fontWeight: 600, whiteSpace: "nowrap" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.map((row, i) => (
                  <tr key={i} style={{ borderBottom: "1px solid var(--border)", transition: "background 0.15s" }}
                    onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-card-hover)")}
                    onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}>
                    <td style={{ padding: "10px 14px", color: "var(--text-muted)" }}>{String(i + 1).padStart(3, "0")}</td>
                    <td style={{ padding: "10px 14px", color: "var(--text-primary)", fontWeight: 500, maxWidth: "200px" }}>
                      <div style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={row.nama_rs}>
                        {row.nama_rs || "—"}
                      </div>
                    </td>
                    <td style={{ padding: "10px 14px", color: "var(--text-secondary)", maxWidth: "180px" }}>
                      <div style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={row.alamat}>
                        {row.alamat || <span style={{ color: "var(--text-muted)" }}>—</span>}
                      </div>
                    </td>
                    <td style={{ padding: "10px 14px", color: "var(--text-secondary)", whiteSpace: "nowrap" }}>
                      {row.telepon || <span style={{ color: "var(--text-muted)" }}>—</span>}
                    </td>
                    <td style={{ padding: "10px 14px", whiteSpace: "nowrap" }}>
                      {row.rating ? (
                        <span style={{ color: "var(--accent-warning)", fontWeight: 600 }}>★ {row.rating}</span>
                      ) : <span style={{ color: "var(--text-muted)" }}>—</span>}
                    </td>
                    <td style={{ padding: "10px 14px", color: "var(--text-secondary)", whiteSpace: "nowrap" }}>
                      {row.provinsi || <span style={{ color: "var(--text-muted)" }}>—</span>}
                    </td>
                    <td style={{ padding: "10px 14px", whiteSpace: "nowrap" }}>
                      {row.latitude && row.longitude ? (
                        <a href={`https://maps.google.com/?q=${row.latitude},${row.longitude}`} target="_blank" rel="noreferrer"
                          style={{ fontSize: "10px", color: "var(--accent-secondary)", textDecoration: "none" }}>
                          📍 {parseFloat(row.latitude).toFixed(4)}, {parseFloat(row.longitude).toFixed(4)}
                        </a>
                      ) : <span style={{ color: "var(--text-muted)" }}>—</span>}
                    </td>
                    <td style={{ padding: "10px 14px" }}>
                      <span style={{
                        fontSize: "9px", padding: "2px 7px", borderRadius: "3px", letterSpacing: "0.08em",
                        background: row.status === "OK" ? "#00ff8815" : row.status === "NOT_FOUND" ? "#0088ff15" : "#ff335515",
                        color: row.status === "OK" ? "var(--accent)" : row.status === "NOT_FOUND" ? "var(--accent-secondary)" : "var(--accent-danger)",
                        border: `1px solid ${row.status === "OK" ? "#00ff8830" : row.status === "NOT_FOUND" ? "#0088ff30" : "#ff335530"}`,
                      }}>
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div style={{ padding: "10px 16px", borderTop: "1px solid var(--border)", fontSize: "9px", color: "var(--text-muted)", display: "flex", justifyContent: "space-between" }}>
          <span>Menampilkan {data.length} dari {total} data</span>
          <span style={{ color: "var(--accent-secondary)" }}>Auto-refresh tiap 8s</span>
        </div>
      </div>
    </div>
  );
}