import type { Candle } from "./types";

/** Chart timeframes. Signals are always decided on 4h closes; shorter frames show the move inside the bar. */
export const INTERVALS = ["1m", "15m", "1h", "4h"] as const;
export type Interval = (typeof INTERVALS)[number];
export const IV_SECONDS: Record<Interval, number> = { "1m": 60, "15m": 900, "1h": 3600, "4h": 14400 };

/** A trade tick folded into the forming candle, or the first tick of a new candle. Null if the tick is older. */
export function foldTick(last: Candle, price: number, tsMs: number, iv: number): Candle | null {
  const t = Math.floor(tsMs / 1000);
  if (t < last.time) return null;
  if (t >= last.time + iv) {
    const open = last.close;
    return { time: t - (t % iv), open, high: Math.max(open, price), low: Math.min(open, price), close: price };
  }
  return { ...last, close: price, high: Math.max(last.high, price), low: Math.min(last.low, price) };
}

/** The engine's 4h line clipped to the candles on screen and carried to the newest candle, so a 1m chart
 *  isn't stretched back weeks and the levels reach the live price. */
export function clipLine(points: { time: number; value: number }[], t0: number, t1: number) {
  const inside = points.filter((p) => p.time >= t0 && p.time <= t1);
  const before = [...points].reverse().find((p) => p.time < t0);
  const out = before ? [{ time: t0, value: before.value }, ...inside.filter((p) => p.time > t0)] : inside;
  const last = out[out.length - 1];
  if (last && last.time < t1) out.push({ time: t1, value: last.value });
  return out;
}
