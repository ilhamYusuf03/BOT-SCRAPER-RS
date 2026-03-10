"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { botApi, BotStatus, LogEntry } from "@/lib/api";

const DEFAULT_STATUS: BotStatus = {
  running: false,
  pid: null,
  runtime: null,
  scraped: 0,
  total_input: 0,
  progress: 0,
  config: {},
  log_count: 0,
};

export function useBotStatus(pollInterval = 2000) {
  const [status, setStatus]   = useState<BotStatus>(DEFAULT_STATUS);
  const [logs, setLogs]       = useState<LogEntry[]>([]);
  const [error, setError]     = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Deduplicate logs by id
  const seenIds = useRef<Set<number>>(new Set());

  const addLog = useCallback((entry: LogEntry) => {
    if (seenIds.current.has(entry.id)) return; // skip duplikat
    seenIds.current.add(entry.id);
    // Batas size set biar ga bocor memori
    if (seenIds.current.size > 1000) {
      const arr = Array.from(seenIds.current);
      seenIds.current = new Set(arr.slice(-500));
    }
    setLogs((prev) => [entry, ...prev].slice(0, 300));
  }, []);

  // Poll status setiap N detik
  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const s = await botApi.status();
        if (alive) { setStatus(s); setError(null); }
      } catch {
        if (alive) setError("API tidak bisa dihubungi — pastikan backend berjalan.");
      }
    };
    tick();
    const id = setInterval(tick, pollInterval);
    return () => { alive = false; clearInterval(id); };
  }, [pollInterval]);

  // SSE stream — hanya 1 koneksi, tidak re-subscribe
  useEffect(() => {
    // Load existing logs
    botApi.logs(200).then((r) => {
      r.logs.forEach((entry) => addLog(entry));
    }).catch(() => {});

    // Subscribe SSE
    const unsub = botApi.streamLogs(addLog);
    return unsub;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // intentionally empty — hanya mount sekali

  const start = useCallback(async (config = {}) => {
    setLoading(true);
    setError(null);
    try { await botApi.start(config); }
    catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }, []);

  const stop = useCallback(async () => {
    setLoading(true);
    try { await botApi.stop(); }
    catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }, []);

  const kill = useCallback(async () => {
    setLoading(true);
    try { await botApi.kill(); }
    catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }, []);

  const clearLogs = useCallback(async () => {
    await botApi.clearLogs();
    setLogs([]);
    seenIds.current.clear();
  }, []);

  return { status, logs, error, loading, start, stop, kill, clearLogs };
}