import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "./components/Sidebar";

export const metadata: Metadata = {
  title: "BOT Dashboard — Scraper Monitor",
  description: "Real-time monitoring dashboard",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="id" suppressHydrationWarning>
      <body>
        <div style={{ display: "flex", minHeight: "100vh" }}>
          <Sidebar />
          <main
            style={{
              flex: 1,
              marginLeft: "var(--sidebar-width)",
              padding: "24px",
              minHeight: "100vh",
              backgroundColor: "var(--bg-primary)",
            }}
          >
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}