import { useEffect, useRef, useState } from "react";
import { get } from "./api";
import { connectKlines } from "./binance";
import { SYMBOL } from "./config";
import { foldTick, Interval, IV_SECONDS } from "./liveCandles";
import type { Candle, Candles, Tick } from "./types";

/**
 * Live candles for one market and timeframe: a snapshot from the KorouX server (Binance futures), the
 * Binance candle stream on top, and every trade tick folded into the forming candle. After a reconnect the
 * snapshot is fetched again, so there are never gaps. Falls back to the engine's 4h bars when needed.
 */
export function useLiveCandles(asset: string, interval: Interval, tick?: Tick, fallback?: Candle[]) {
  const [candles, setCandles] = useState<Candle[]>([]);
  const [source, setSource] = useState<"loading" | "live" | "engine" | "error">("loading");
  const fb = useRef(fallback); fb.current = fallback;
  const cur = useRef<Candle[]>([]);
  const set = (cs: Candle[]) => { cur.current = cs; setCandles(cs); };

  useEffect(() => {
    let alive = true, opened = 0;
    setSource("loading"); set([]);
    const load = async () => {
      try {
        const r = await get<Candles>(`/api/candles/${asset}?interval=${interval}&limit=300`);
        if (!alive) return;
        set(r.candles); setSource(r.source === "engine" ? "engine" : "live");
      } catch {
        if (!alive) return;
        if (interval === "4h" && fb.current?.length) { set(fb.current); setSource("engine"); } else setSource("error");
      }
    };
    load();
    const upsert = (c: Candle) => {
      const cs = cur.current, last = cs[cs.length - 1];
      if (!last || c.time < last.time) return;
      set(c.time === last.time ? [...cs.slice(0, -1), c] : [...cs.slice(-299), c]);
    };
    const dispose = connectKlines(SYMBOL[asset], interval, (k) => alive && upsert({ time: Math.floor(k.openTime / 1000),
      open: k.open, high: k.high, low: k.low, close: k.close }), () => { if (opened++ > 0) load(); });
    const roll = setInterval(() => {                       // a quiet market still rolls to the next candle on time
      const last = cur.current[cur.current.length - 1];
      if (last && Date.now() / 1000 >= last.time + IV_SECONDS[interval]) {
        const nb = foldTick(last, last.close, Date.now(), IV_SECONDS[interval]);
        if (nb) upsert(nb);
      }
    }, 1000);
    const refresh = setInterval(load, 60_000);                  // self-heal: re-sync with the server each minute
    return () => { alive = false; dispose(); clearInterval(roll); clearInterval(refresh); };
  }, [asset, interval]);

  useEffect(() => {                                      // every tick moves the forming candle
    const last = cur.current[cur.current.length - 1];
    if (!last || !tick) return;
    const nb = foldTick(last, tick.price, tick.ts, IV_SECONDS[interval]);
    if (!nb) return;
    const cs = cur.current;
    set(nb.time === last.time ? [...cs.slice(0, -1), nb] : [...cs.slice(-299), nb]);
  }, [tick, interval]);

  return { candles, source };
}
