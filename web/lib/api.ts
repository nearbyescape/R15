import { API_URL, WS_URL } from "./config";

export async function get<T>(path: string): Promise<T> {
  const r = await fetch(API_URL + path, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

export async function send<T>(path: string, method: string, body?: unknown): Promise<T> {
  const r = await fetch(API_URL + path, { method, headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

/** Backend WebSocket with automatic reconnect. Returns a disposer. */
export function connectEngine(onMessage: (m: any) => void, onStatus: (up: boolean) => void): () => void {
  let ws: WebSocket | null = null, closed = false, retry = 1000, ping: ReturnType<typeof setInterval>;
  const open = () => {
    ws = new WebSocket(WS_URL);
    ws.onopen = () => { retry = 1000; onStatus(true); ping = setInterval(() => ws?.readyState === 1 && ws.send("ping"), 20000); };
    ws.onmessage = (e) => { try { onMessage(JSON.parse(e.data)); } catch { /* ignore */ } };
    ws.onclose = () => { clearInterval(ping); onStatus(false); if (!closed) setTimeout(open, (retry = Math.min(retry * 2, 15000))); };
    ws.onerror = () => ws?.close();
  };
  open();
  return () => { closed = true; clearInterval(ping); ws?.close(); };
}
