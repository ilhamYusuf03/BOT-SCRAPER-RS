"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  {
    href: "/",
    label: "OVERVIEW",
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <rect x="3" y="3" width="7" height="7" />
        <rect x="14" y="3" width="7" height="7" />
        <rect x="3" y="14" width="7" height="7" />
        <rect x="14" y="14" width="7" height="7" />
      </svg>
    ),
  },
  {
    href: "/logs",
    label: "BOT LOGS",
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="16" y1="13" x2="8" y2="13" />
        <line x1="16" y1="17" x2="8" y2="17" />
        <polyline points="10 9 9 9 8 9" />
      </svg>
    ),
  },
  {
    href: "/hospitals",
    label: "HOSPITALS",
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
        <polyline points="9 22 9 12 15 12 15 22" />
      </svg>
    ),
  },
  {
    href: "/output",
    label: "OUTPUT DATA",
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <ellipse cx="12" cy="5" rx="9" ry="3" />
        <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3" />
        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
      </svg>
    ),
  },
  {
    href: "/settings",
    label: "SETTINGS",
    icon: (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <circle cx="12" cy="12" r="3" />
        <path d="M19.07 4.93l-1.41 1.41M4.93 4.93l1.41 1.41M4.93 19.07l1.41-1.41M19.07 19.07l-1.41-1.41M12 2v2M12 20v2M2 12h2M20 12h2" />
      </svg>
    ),
  },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [botStatus] = useState<"active" | "idle" | "error">("active");

  return (
    <aside
      style={{
        width: "var(--sidebar-width)",
        height: "100vh",
        position: "fixed",
        left: 0,
        top: 0,
        backgroundColor: "var(--bg-secondary)",
        borderRight: "1px solid var(--border)",
        display: "flex",
        flexDirection: "column",
        padding: "16px 12px",
        zIndex: 100,
      }}
    >
      {/* Logo */}
      <div style={{ padding: "8px 4px 20px", borderBottom: "1px solid var(--border)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "6px" }}>
          <div
            style={{
              width: "28px",
              height: "28px",
              background: "var(--accent-dim)",
              border: "1px solid #00ff8840",
              borderRadius: "6px",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#00ff88" strokeWidth="2">
              <path d="M12 2L2 7l10 5 10-5-10-5z" />
              <path d="M2 17l10 5 10-5M2 12l10 5 10-5" />
            </svg>
          </div>
          <div>
            <div style={{ fontFamily: "'Roboto', sans-serif",fontStyle:"italic", fontWeight: 800, fontSize: "14px", color: "red", letterSpacing: "0.05em" }}>
              SCRAPER
            </div>
            <div style={{ fontSize: "9.5px", color: "silver", letterSpacing: "0.1em" }}>
              MONITORING DASHBOARD
            </div>
          </div>
        </div>
      </div>

      {/* Bot Status */}
      <div
        style={{
          margin: "16px 0",
          padding: "10px 12px",
          background: "var(--bg-card)",
          border: "1px solid var(--border)",
          borderRadius: "6px",
        }}
      >
        <div style={{ fontSize: "9px", color: "grey", letterSpacing: "0.1em", marginBottom: "8px" }}>
          BOT STATUS
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <div className={`status-dot ${botStatus}`} />
          <span style={{ fontSize: "11px", color: botStatus === "active" ? "var(--accent)" : "var(--text-secondary)", fontWeight: 600 }}>
            {botStatus === "active" ? "RUNNING" : botStatus === "idle" ? "IDLE" : "ERROR"}
          </span>
        </div>
        <div style={{ marginTop: "8px" }}>
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: "68%" }} />
          </div>
          <div style={{ fontSize: "9px", color: "var(--text-muted)", marginTop: "4px" }}>
            68% — 1,203 / 1,769 scraped
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex: 1, display: "flex", flexDirection: "column", gap: "2px" }}>
        <div style={{ fontSize: "9px", color: "var(--text-muted)", letterSpacing: "0.1em", padding: "0 4px", marginBottom: "6px" }}>
          NAVIGATION
        </div>
        {navItems.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`sidebar-link ${pathname === item.href ? "active" : ""}`}
          >
            {item.icon}
            {item.label}
          </Link>
        ))}
      </nav>

      {/* Footer */}
      <div style={{ borderTop: "1px solid var(--border)", paddingTop: "12px" }}>
        <div style={{ fontSize: "9px", color: "var(--text-muted)", textAlign: "center", lineHeight: 1.6 }}>
          v1.0.0 — BOT SCRAPER
          <br />
          <span style={{ color: "var(--accent)", opacity: 0.6 }}>● LIVE</span>
        </div>
      </div>
    </aside>
  );
}