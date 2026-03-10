"use client";

import { useState } from "react";

export default function SettingsPage() {
  const [delay, setDelay] = useState("2.5");
  const [retries, setRetries] = useState("3");
  const [timeout, setTimeout_] = useState("10");
  const [useProxy, setUseProxy] = useState(true);
  const [useCaptcha, setUseCaptcha] = useState(true);
  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const Toggle = ({ value, onChange }: { value: boolean; onChange: () => void }) => (
    <div
      onClick={onChange}
      style={{
        width: "40px", height: "22px",
        background: value ? "var(--accent-dim)" : "var(--bg-primary)",
        border: `1px solid ${value ? "#00ff8840" : "var(--border)"}`,
        borderRadius: "12px", cursor: "pointer", position: "relative", transition: "all 0.2s",
      }}
    >
      <div style={{
        width: "16px", height: "16px", borderRadius: "50%",
        background: value ? "var(--accent)" : "var(--text-muted)",
        position: "absolute", top: "2px",
        left: value ? "20px" : "2px", transition: "all 0.2s",
        boxShadow: value ? "0 0 6px var(--accent)" : "none",
      }} />
    </div>
  );

  return (
    <div style={{ maxWidth: "640px", animation: "fadeInUp 0.4s ease" }}>
      <div style={{ marginBottom: "28px" }}>
        <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.15em", marginBottom: "6px" }}>
          SYSTEM / SETTINGS
        </div>
        <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: "24px" }}>
          Bot Config
        </h1>
        <p style={{ fontSize: "11px", color: "var(--text-secondary)", marginTop: "4px" }}>
          Konfigurasi parameter scraper bot
        </p>
      </div>

      {/* Scraper Config */}
      <div className="card" style={{ padding: "20px", marginBottom: "16px" }}>
        <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.12em", marginBottom: "16px" }}>
          SCRAPER PARAMETERS
        </div>

        {[
          { label: "DELAY ANTAR REQUEST (detik)", value: delay, onChange: setDelay, hint: "Delay antara setiap request ke website" },
          { label: "MAX RETRIES", value: retries, onChange: setRetries, hint: "Jumlah percobaan ulang jika gagal" },
          { label: "REQUEST TIMEOUT (detik)", value: timeout, onChange: setTimeout_, hint: "Batas waktu tunggu per request" },
        ].map((field) => (
          <div key={field.label} style={{ marginBottom: "18px" }}>
            <label style={{ fontSize: "9px", color: "var(--text-muted)", letterSpacing: "0.12em", display: "block", marginBottom: "6px" }}>
              {field.label}
            </label>
            <input
              value={field.value}
              onChange={(e) => field.onChange(e.target.value)}
              style={{
                width: "100%", padding: "9px 12px",
                background: "var(--bg-primary)", border: "1px solid var(--border)",
                borderRadius: "5px", color: "var(--text-primary)",
                fontSize: "13px", fontFamily: "'JetBrains Mono', monospace", outline: "none",
                transition: "border-color 0.2s",
              }}
              onFocus={(e) => (e.target.style.borderColor = "#00ff8840")}
              onBlur={(e) => (e.target.style.borderColor = "var(--border)")}
            />
            <div style={{ fontSize: "9px", color: "var(--text-muted)", marginTop: "4px" }}>{field.hint}</div>
          </div>
        ))}
      </div>

      {/* Toggles */}
      <div className="card" style={{ padding: "20px", marginBottom: "16px" }}>
        <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.12em", marginBottom: "16px" }}>
          FEATURES
        </div>

        {[
          { label: "PROXY ROTATION", sub: "Rotasi IP otomatis saat terdeteksi rate limit", value: useProxy, onChange: () => setUseProxy((v) => !v) },
          { label: "AUTO CAPTCHA SOLVER", sub: "Gunakan RecaptchaSolver untuk bypass CAPTCHA", value: useCaptcha, onChange: () => setUseCaptcha((v) => !v) },
        ].map((t) => (
          <div key={t.label} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
            <div>
              <div style={{ fontSize: "11px", color: "var(--text-primary)", fontWeight: 500, letterSpacing: "0.05em" }}>{t.label}</div>
              <div style={{ fontSize: "10px", color: "var(--text-muted)", marginTop: "2px" }}>{t.sub}</div>
            </div>
            <Toggle value={t.value} onChange={t.onChange} />
          </div>
        ))}
      </div>

      {/* Save */}
      <button
        onClick={handleSave}
        style={{
          width: "100%", padding: "12px",
          background: saved ? "#00ff8815" : "var(--accent)",
          color: saved ? "var(--accent)" : "var(--bg-primary)",
          border: saved ? "1px solid #00ff8840" : "none",
          borderRadius: "6px", fontSize: "12px", fontWeight: 700,
          fontFamily: "'JetBrains Mono', monospace", letterSpacing: "0.1em",
          cursor: "pointer", transition: "all 0.3s",
        }}
      >
        {saved ? "✓ TERSIMPAN" : "SIMPAN KONFIGURASI"}
      </button>
    </div>
  );
}