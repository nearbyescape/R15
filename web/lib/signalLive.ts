import type { ChartData, Order, Position, SignalEvent } from "./types";

/** A signal seen against the live price: where price is between the stop, the entry and the profit side. */
export interface LiveView {
  kind: "order" | "open" | "closed" | "gone" | "none";
  dir: 1 | -1; stop?: number; entry?: number; now?: number; exit?: number; risk?: number;   // risk: price distance of 1R
  r?: number; pnl?: number; note: string; tone: "gain" | "loss" | "muted" | "ink";
}

export function liveView(s: SignalEvent, positions: Position[], orders: Order[], now?: number): LiveView {
  const dir = s.side === "SHORT" ? -1 : 1;
  const pos = positions.find((p) => p.label === s.label);
  const rOf = (entry: number, stop0: number, px: number, p?: Position) =>
    p && p.risk0 ? (dir * p.qty * (px - entry)) / p.risk0 : (dir * (px - entry)) / Math.abs(entry - stop0 || 1);
  if (s.type === "TEST") return { kind: "none", dir, note: "", tone: "muted" };
  const riskOf = (e?: { risk0?: number; qty?: number }) => (e?.risk0 && e.qty ? e.risk0 / e.qty : undefined);
  if (s.type === "CLOSED")
    return { kind: "closed", dir, entry: s.entry, stop: s.stop, risk: riskOf(s), exit: s.exit, r: s.r, note: `Closed ${(s.r ?? 0) >= 0 ? "+" : ""}${(s.r ?? 0).toFixed(2)}R`,
      tone: (s.r ?? 0) >= 0 ? "gain" : "loss" };
  if (s.type === "ORDER" && !pos) {
    const ord = orders.find((o) => o.label === s.label);
    const pending = ord && Math.abs(ord.price - (s.price ?? 0)) < 1e-9;
    if (!pending) return { kind: "gone", dir, entry: s.price, stop: s.stop, note: "No longer pending", tone: "muted" };
    if (now == null || s.price == null) return { kind: "order", dir, entry: s.price, stop: s.stop, note: "Waiting to fill", tone: "ink" };
    const away = (100 * dir * (now - s.price)) / s.price;                  // >0: price is past the limit, no fill yet
    return { kind: "order", dir, entry: s.price, stop: s.stop, now,
      note: away > 0 ? `Waiting to fill · price ${away.toFixed(2)}% ${dir > 0 ? "above" : "below"} the limit` : "Price is at the limit · should fill",
      tone: away > 0 ? "ink" : "gain" };
  }
  if (pos) {
    const px = now ?? pos.mark;
    const r = rOf(pos.entry, pos.entry - dir * (pos.risk0 / (pos.qty || 1)), px, pos);
    const toStop = (100 * Math.abs(px - pos.stop)) / px;
    return { kind: "open", dir, entry: pos.entry, stop: pos.stop, now: px, r, risk: riskOf(pos), pnl: dir * pos.qty * (px - pos.entry),
      note: `Open ${r >= 0 ? "+" : ""}${r.toFixed(2)}R · stop ${toStop.toFixed(2)}% away${pos.locked_in ? " · profit locked in" : ""}`,
      tone: r >= 0 ? "gain" : "loss" };
  }
  return { kind: "gone", dir, entry: s.entry ?? s.price, stop: s.stop, risk: riskOf(s), note: "Trade closed since", tone: "muted" };
}

/** Geometry of the trade bar, in R (1R = the risk at entry): risk on the left, profit on the right for
 *  longs and shorts alike. pct() maps an R value to a position on the bar. */
export function barGeometry(v: LiveView) {
  if (v.kind === "none" || v.entry == null || v.stop == null) return null;
  const entry = v.entry, R = v.risk || Math.abs(entry - v.stop) || entry * 0.01;
  const g = (p: number) => (v.dir * (p - entry)) / R;
  const stopR = g(v.stop), nowR = v.now != null ? g(v.now) : null, exitR = v.exit != null ? g(v.exit) : null;
  const vals = [-1, stopR, 0, ...(nowR != null ? [nowR] : []), ...(exitR != null ? [exitR] : [])];
  const lo = Math.min(...vals) - 0.25, hi = Math.max(1.2, ...vals) + 0.35;
  const pct = (r: number) => (100 * (r - lo)) / (hi - lo);
  const step = hi - lo > 12 ? 5 : hi - lo > 6 ? 2 : 1;                       // keep the R ticks readable
  const rs: number[] = [];
  for (let k = step; k < hi - 0.1; k += step) rs.push(k);
  return { R, stopR, nowR, exitR, lo, hi, pct, rs, step, locked: stopR > 0.001 };
}
export const fmtR = (r: number) => `${r >= 0 ? "+" : ""}${r.toFixed(r !== 0 && Math.abs(r) < 10 ? 2 : 1)}R`;

/** How close each market is to firing its next signal: the nearest breakout level in the trend's direction. */
export interface Trigger { asset: string; up: boolean; level: number; n: string; dist: number; crossed: boolean; price: number }
export function nextTrigger(asset: string, c: ChartData | undefined, price?: number): Trigger | null {
  if (!c || price == null) return null;
  const ema = c.levels.ema200;
  const up = ema == null || price > ema;
  const lv = Object.entries(up ? c.levels.upper : c.levels.lower).filter(([, v]) => v != null) as [string, number][];
  if (!lv.length) return null;
  const [n, level] = lv.reduce((b, x) => (Math.abs(x[1] - price) < Math.abs(b[1] - price) ? x : b));
  const crossed = up ? price > level : price < level;
  return { asset, up, level, n, price, crossed, dist: (100 * Math.abs(level - price)) / price };
}
