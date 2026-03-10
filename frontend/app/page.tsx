"use client";

import { useEffect, useState } from "react";
import BotControl from "./components/BotControl";

function LiveClock() {
  const [time, setTime] = useState("");
  useEffect(() => {
    const tick = () => setTime(new Date().toLocaleTimeString("id-ID", { hour12: false }));
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, []);
  return <span>{time}</span>;
}

export default function Home() {
  return (
    <div style={{ maxWidth: "1200px", animation: "fadeInUp 0.4s ease" }}>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "28px" }}>
        <div>
          <div style={{ fontSize: "10px", color: "var(--text-muted)", letterSpacing: "0.15em", marginBottom: "6px" }}>
            SYSTEM / OVERVIEW
          </div>
          <h1 style={{ fontFamily: "sans-serif", fontStyle:"italic", fontWeight: 800, fontSize: "24px", color: "silver" }}>
            Dashboard Monitoring
          </h1>
          <p style={{ fontSize: "11px", color: "var(--text-secondary)", marginTop: "4px" }}>
            Controls & monitoring real-time
          </p>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontSize: "20px", fontWeight: 700, color: "var(--accent)", letterSpacing: "0.05em" }}>
            <LiveClock />
            <span className="cursor-blink" />
          </div>
          <div style={{ fontSize: "10px", color: "var(--text-muted)", marginTop: "2px" }}>WIB — Jakarta, ID</div>
        </div>
      </div>

      {/* Bot Control Panel */}
      <BotControl />
    </div>
  );
}