import { NAME } from "./config";
import { price, usd } from "./format";
import type { Order, Position, SignalEvent } from "./types";

export interface InfoRow { label: string; value: string; copy?: string; tone?: "gain" | "loss" }
export interface SignalInfo { headline: string; steps: string[]; rows: InfoRow[]; why: string;
  status: { text: string; tone: "live" | "done" | "muted" } }

const dt = (sec?: number) => (sec ? new Date(sec * 1000).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "—");
const days = (h?: number) => (h == null ? "—" : h >= 48 ? `${(h / 24).toFixed(1)} days` : `${Math.round(h)} hours`);
const qtyFmt = (q?: number) => (q == null ? "—" : q >= 100 ? q.toFixed(1) : q >= 1 ? q.toFixed(3) : q.toFixed(4));
const REASON: Record<string, string> = { stop: "stop hit", exit_signal: "exit signal (midline crossed)", reverse: "reversed by an opposite breakout", time: "time limit", closed: "closed" };

/** Everything a signal card shows: what to do on the exchange, the numbers, and why the engine said it. */
export function signalInfo(s: SignalEvent, positions: Position[], orders: Order[]): SignalInfo {
  const a = s.asset, long = s.side === "LONG", sym = s.symbol ?? "", n = s.sleeve;
  const p = (v?: number) => price(v, a);
  const rows: InfoRow[] = [];
  const add = (label: string, v: number | undefined, fmt: (x: number) => string, copy = false, tone?: InfoRow["tone"]) =>
    v != null && isFinite(v) && rows.push({ label, value: fmt(v), copy: copy ? String(+v.toPrecision(10)) : undefined, tone });
  const why = n
    ? `${n}-bar ${long ? "breakout" : "breakdown"}: the 4h close went ${long ? "above the highest high" : "below the lowest low"} of the last ${n} bars, ` +
      `with price ${long ? "above" : "below"} the 200 EMA (${long ? "uptrend, longs only" : "downtrend, shorts only"}). ` +
      `The stop trails the ${n}-bar channel midline and only ever moves in your favour.`
    : "A message from the KorouX engine.";
  const pos = positions.find((x) => x.label === s.label), ord = orders.find((x) => x.label === s.label);
  let headline = s.title, steps: string[] = [];
  let status: SignalInfo["status"] = { text: "", tone: "muted" };

  switch (s.type) {
    case "ORDER":
      headline = `Place a ${long ? "buy" : "sell"} limit order on ${NAME[a]}`;
      steps = [
        `On Binance Futures open ${sym} Perpetual and choose Limit, ${long ? "Buy / Long" : "Sell / Short"}.`,
        `Price ${p(s.price)}, size ${qtyFmt(s.qty)} ${a === "GOLD" || a === "SILVER" ? "oz" : a} (about ${usd(s.notional)} USDT).`,
        `Add a Stop-Market at ${p(s.stop)} (${(s.stop_pct ?? 0).toFixed(2)}% away), reduce-only. That caps the loss at about ${usd(s.risk_usdt)} USDT.`,
        `If it hasn't filled by ${dt(s.expires)}, cancel it. The engine re-checks at every 4h close.`,
      ];
      add("Limit price", s.price, p, true); add("Stop", s.stop, p, true); add("Size", s.qty, qtyFmt, true);
      add("Notional", s.notional, (x) => `${usd(x)} USDT`); add("Risk if stopped", s.risk_usdt, (x) => `${usd(x)} USDT`, false, "loss");
      add("Stop distance", s.stop_pct, (x) => `${x.toFixed(2)}%`);
      rows.push({ label: "Cancel if unfilled by", value: dt(s.expires) });
      if (s.model_mult != null) {
        rows.push({ label: "Model rating", value: `${s.model_rating ?? ""} · ${s.model_mult.toFixed(2)}x${s.model_applied ? " (in size)" : " (info only)"}`,
          tone: s.model_rating === "strong" ? "gain" : s.model_rating === "weak" ? "loss" : undefined });
      }
      status = pos ? { text: "Filled: the position is open", tone: "live" }
        : ord && Math.abs(ord.price - (s.price ?? 0)) < 1e-9 ? { text: "Waiting to fill", tone: "live" }
        : { text: "No longer pending (filled, replaced or expired)", tone: "muted" };
      break;
    case "FILLED":
      headline = `${NAME[a]} ${long ? "long" : "short"} is open`;
      steps = [
        `Your limit at ${p(s.entry)} filled. Make sure the Stop-Market at ${p(s.stop)} is in place.`,
        `Hold until the stop is hit. Typical hold for this sleeve is ${days(s.hold_median_h)}; most finish within ${days(s.hold_p90_h)}.`,
        "KorouX tells you every time the stop should move up (or down for shorts).",
      ];
      add("Entry", s.entry, p, true); add("Stop", s.stop, p, true); add("Size", s.qty, qtyFmt);
      add("Risk at entry", s.risk0, (x) => `${usd(x)} USDT`, false, "loss");
      rows.push({ label: "Typical exit around", value: dt(s.typical_exit) }, { label: "Review by", value: dt(s.review_by) });
      status = pos ? { text: `Open now · ${pos.r >= 0 ? "+" : ""}${pos.r.toFixed(2)}R`, tone: "live" } : { text: "Closed since", tone: "done" };
      break;
    case "STOP_MOVE": {
      const locked = s.entry != null && s.stop != null && (long ? s.stop > s.entry : s.stop < s.entry);
      headline = `Move your ${NAME[a]} stop to ${p(s.stop)}`;
      steps = [
        `Edit the Stop-Market on ${sym}: from ${p(s.prev_stop)} to ${p(s.stop)}.`,
        locked ? "The new stop is past your entry, so this trade can no longer lose money." : "The new stop cuts the risk on this trade.",
        "Never move a stop the other way: the system only tightens it.",
      ];
      add("New stop", s.stop, p, true); add("Previous stop", s.prev_stop, p); add("Entry", s.entry, p);
      add("Open P&L", s.r, (x) => `${x >= 0 ? "+" : ""}${x.toFixed(2)}R`, false, (s.r ?? 0) >= 0 ? "gain" : "loss");
      status = pos ? (Math.abs(pos.stop - (s.stop ?? 0)) < 1e-9 ? { text: "This is the current stop", tone: "live" }
        : { text: `Stop has moved again, now ${p(pos.stop)}`, tone: "muted" }) : { text: "Trade closed since", tone: "done" };
      break;
    }
    case "CLOSED":
      headline = `${NAME[a]} ${long ? "long" : "short"} closed at ${(s.r ?? 0) >= 0 ? "+" : ""}${(s.r ?? 0).toFixed(2)}R`;
      steps = [
        `Exit at ${p(s.exit)}: ${REASON[s.reason ?? "closed"] ?? s.reason}.`,
        `If your exchange position is still open (for example, the stop didn't trigger), close ${sym} at market now.`,
        "Cancel any leftover stop orders for it.",
      ];
      add("Entry", s.entry, p); add("Exit", s.exit, p);
      add("Result", s.r, (x) => `${x >= 0 ? "+" : ""}${x.toFixed(2)}R`, false, (s.r ?? 0) >= 0 ? "gain" : "loss");
      status = { text: "Done", tone: "done" };
      break;
    default:
      steps = ["This is a test alert: if you saw and heard it, alerts work on this device."];
      status = { text: "Test", tone: "muted" };
  }
  if (n) rows.push({ label: "Sleeve", value: `${n}-bar ${long ? "breakout" : "breakdown"}` });
  if (sym) rows.push({ label: "Market", value: `${sym} perpetual`, copy: sym });
  return { headline, steps, rows, why, status };
}
