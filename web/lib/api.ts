import { API_URL, wsUrl } from "./config";

export class AuthRequired extends Error {}

const toLogin = () => {
  if (typeof window !== "undefined" && !/^\/(login|join)/.test(window.location.pathname)) window.location.replace("/login/");
};

async function handle<T>(path: string, r: Response): Promise<T> {
  if (r.status === 401) { toLogin(); throw new AuthRequired("Please sign in."); }
  if (!r.ok) {
    let msg = `${r.status}`;
    try { msg = (await r.json()).detail ?? msg; } catch { /* not json */ }
    throw new Error(msg);
  }
  return r.json();
}

export async function get<T>(path: string): Promise<T> {
  return handle<T>(path, await fetch(API_URL + path, { cache: "no-store", credentials: "include" }));
}

export async function send<T>(path: string, method: string, body?: unknown): Promise<T> {
  return handle<T>(path, await fetch(API_URL + path, { method, credentials: "include",
    headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined }));
}

/** Backend WebSocket (session cookie) with automatic reconnect. Returns a disposer. */
/** trades=true also subscribes to the server's relay of live Binance trades (works where Binance is blocked). */
export function connectEngine(onMessage: (m: any) => void, onStatus: (up: boolean) => void, trades = false): () => void {
  let ws: WebSocket | null = null, closed = false, retry = 1000, ping: ReturnType<typeof setInterval>;
  const open = () => {
    ws = new WebSocket(wsUrl() + (trades ? "?trades=1" : ""));
    ws.onopen = () => { retry = 1000; onStatus(true); ping = setInterval(() => ws?.readyState === 1 && ws.send("ping"), 20000); };
    ws.onmessage = (e) => { try { onMessage(JSON.parse(e.data)); } catch { /* ignore */ } };
    ws.onclose = (e) => {
      clearInterval(ping); onStatus(false);
      if (e.code === 4401) { toLogin(); return; }
      if (!closed) setTimeout(open, (retry = Math.min(retry * 2, 15000)));
    };
    ws.onerror = () => ws?.close();
  };
  open();
  return () => { closed = true; clearInterval(ping); ws?.close(); };
}
