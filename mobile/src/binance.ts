import { BINANCE_WS } from "./config";

export interface AggTrade { symbol: string; price: number; eventTime: number; tradeTime: number; qty: number; agg: number }
export interface Kline { symbol: string; interval: string; openTime: number; open: number; high: number; low: number; close: number; closed: boolean }
type Status = (s: "live" | "connecting" | "down") => void;

/** One reconnecting Binance USD-M futures stream. onOpen also fires after every reconnect (to refill gaps). */
function stream(streams: string[], onData: (d: any) => void, onStatus?: Status, onOpen?: () => void): () => void {
  let ws: WebSocket | null = null, closed = false, retry = 1000;
  const open = () => {
    onStatus?.("connecting");
    ws = new WebSocket(`${BINANCE_WS}?streams=${streams.join("/")}`);
    ws.onopen = () => { retry = 1000; onStatus?.("live"); onOpen?.(); };
    ws.onmessage = (e) => { try { onData(JSON.parse(String(e.data)).data); } catch { /* ignore */ } };
    ws.onclose = () => { onStatus?.("down"); if (!closed) setTimeout(open, (retry = Math.min(retry * 2, 15000))); };
    ws.onerror = () => ws?.close();
  };
  open();
  return () => { closed = true; ws?.close(); };
}

/** Aggregate trades for every market (millisecond ticks). */
export function connectBinance(symbols: string[], onTrade: (t: AggTrade) => void, onStatus: Status): () => void {
  return stream(symbols.map((s) => `${s.toLowerCase()}@aggTrade`), (d) => {
    if (d?.e === "aggTrade") onTrade({ symbol: d.s, price: +d.p, eventTime: d.E, tradeTime: d.T, qty: +d.q, agg: d.a });
  }, onStatus);
}

/** Candles of one market and interval as they form (Binance pushes about every 250 ms). */
export function connectKlines(symbol: string, interval: string, onKline: (k: Kline) => void, onOpen: () => void): () => void {
  return stream([`${symbol.toLowerCase()}@kline_${interval}`], (d) => {
    if (d?.e === "kline") onKline({ symbol: d.s, interval: d.k.i, openTime: d.k.t, open: +d.k.o, high: +d.k.h, low: +d.k.l,
      close: +d.k.c, closed: d.k.x });
  }, undefined, onOpen);
}
