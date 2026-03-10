// frontend/lib/api.ts
const BASE = "http://localhost:8000";

export interface BotStatus {
  running: boolean;
  pid: number | null;
  runtime: number | null;
  scraped: number;
  total_input: number;
  progress: number;
  config: Record<string, any>;
  log_count: number;
}

export interface LogEntry {
  id: number;
  time: string;
  type: "info" | "success" | "warning" | "error";
  msg: string;
}

export interface Hospital {
  nama_rs: string;
  status: string;
}

export interface OutputRow {
  nama_rs: string;
  alamat: string;
  telepon: string;
  rating: string;
  jumlah_ulasan: string;
  jam_operasional: string;
  jumlah_kasur: string;
  provinsi: string;
  website: string;
  latitude: string;
  longitude: string;
  status: string;
}

export interface BotConfig {
  input?: string;
  output?: string;
  workers?: number;
  delay_min?: number;
  delay_max?: number;
  no_coords?: boolean;
  visible?: boolean;
  resume?: boolean;
  proxies?: string | null;
  retry?: boolean;
  retry_captcha?: boolean;
  min_fields?: number;
  restart_every?: number;
}

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

export const botApi = {
  status: () => req<BotStatus>("/status"),
  start:  (config: BotConfig) => req<{ status: string; pid: number }>("/start", { method: "POST", body: JSON.stringify(config) }),
  stop:   () => req<{ status: string }>("/stop", { method: "POST" }),
  kill:   () => req<{ status: string }>("/kill", { method: "POST" }),
  logs:   (limit = 100, level = "all") => req<{ logs: LogEntry[]; total: number }>(`/logs?limit=${limit}&level=${level}`),
  clearLogs: () => req("/logs", { method: "DELETE" }),
  files:  () => req<{ csv: string[]; txt: string[] }>("/files"),
  hospitals: () => req<{ hospitals: Hospital[]; total: number }>("/hospitals"),
  output: (limit = 200, offset = 0, search = "") =>
    req<{ data: OutputRow[]; total: number; fields: string[] }>(`/output?limit=${limit}&offset=${offset}&search=${encodeURIComponent(search)}`),
  streamLogs: (onMessage: (entry: LogEntry) => void): () => void => {
    const es = new EventSource(`${BASE}/logs/stream`);
    es.onmessage = (e) => { try { onMessage(JSON.parse(e.data)); } catch {} };
    return () => es.close();
  },
};