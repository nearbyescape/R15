import { BINANCE_WS } from "./config";

export interface AggTrade { symbol: string; price: number; eventTime: number; tradeTime: number; qty: number }
export interface Kline { symbol: string; openTime: number; open: number; high: number; low: number; close: number; closed: boolean }

/** Live Binance USD-M futures stream (aggregate trades + 4h klines) with automatic reconnect. */
export function connectBinance(symbols: string[], onTrade: (t: AggTrade) => void, onKline: (k: Kline) => void,
                               onStatus: (s: "live" | "connecting" | "down") => void): () => void {
  const streams = symbols.flatMap((s) => [`${s.toLowerCase()}@aggTrade`, `${s.toLowerCase()}@kline_4h`]).join("/");
  let ws: WebSocket | null = null, closed = false, retry = 1000;
  const open = () => {
    onStatus("connecting");
    ws = new WebSocket(`${BINANCE_WS}?streams=${streams}`);
    ws.onopen = () => { retry = 1000; onStatus("live"); };
    ws.onmessage = (e) => {
      const { data: d } = JSON.parse(String(e.data));
      if (d.e === "aggTrade") onTrade({ symbol: d.s, price: +d.p, eventTime: d.E, tradeTime: d.T, qty: +d.q });
      else if (d.e === "kline") onKline({ symbol: d.s, openTime: d.k.t, open: +d.k.o, high: +d.k.h, low: +d.k.l,
        close: +d.k.c, closed: d.k.x });
    };
    ws.onclose = () => { onStatus("down"); if (!closed) setTimeout(open, (retry = Math.min(retry * 2, 15000))); };
    ws.onerror = () => ws?.close();
  };
  open();
  return () => { closed = true; ws?.close(); };
}
