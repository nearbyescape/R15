import { API_URL, WS_URL } from "./config";
import { getToken } from "./session";

export class AuthRequired extends Error {}
let onAuthLost: () => void = () => undefined;
export const setOnAuthLost = (fn: () => void) => { onAuthLost = fn; };

const headers = (json = false): Record<string, string> => {
  const h: Record<string, string> = json ? { "Content-Type": "application/json" } : {};
  const t = getToken();
  if (t) h.Authorization = `Bearer ${t}`;
  return h;
};

async function handle<T>(r: Response): Promise<T> {
  if (r.status === 401) { onAuthLost(); throw new AuthRequired("Please sign in."); }
  if (!r.ok) {
    let msg = `${r.status}`;
    try { msg = (await r.json()).detail ?? msg; } catch { /* not json */ }
    throw new Error(msg);
  }
  return r.json();
}

export async function get<T>(path: string, timeoutMs = 20000): Promise<T> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);          // a dead network must not hang the app
  try {
    return await handle<T>(await fetch(API_URL + path, { headers: headers(), signal: ctl.signal }));
  } catch (e) {
    if ((e as Error)?.name === "AbortError") throw new Error("The KorouX server did not answer in time.");
    throw e;
  } finally { clearTimeout(timer); }
}
export async function send<T>(path: string, method: string, body?: unknown): Promise<T> {
  return handle<T>(await fetch(API_URL + path, { method, headers: headers(true), body: body ? JSON.stringify(body) : undefined }));
}

/** trades=true also subscribes to the server's relay of live Binance trades (works where Binance is blocked). */
export function connectEngine(onMessage: (m: any) => void, onStatus: (up: boolean) => void, trades = false): () => void {
  let ws: WebSocket | null = null, closed = false, retry = 1000;
  let ping: ReturnType<typeof setInterval> | undefined;
  const open = () => {
    ws = new WebSocket(`${WS_URL}?token=${encodeURIComponent(getToken() ?? "")}${trades ? "&trades=1" : ""}`);
    ws.onopen = () => { retry = 1000; onStatus(true); ping = setInterval(() => ws?.readyState === 1 && ws.send("ping"), 20000); };
    ws.onmessage = (e) => { try { onMessage(JSON.parse(String(e.data))); } catch { /* ignore */ } };
    ws.onclose = (e) => {
      if (ping) clearInterval(ping); onStatus(false);
      if (e.code === 4401) { onAuthLost(); return; }
      if (!closed) setTimeout(open, (retry = Math.min(retry * 2, 15000)));
    };
    ws.onerror = () => ws?.close();
  };
  open();
  return () => { closed = true; if (ping) clearInterval(ping); ws?.close(); };
}
