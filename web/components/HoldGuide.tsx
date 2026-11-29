"use client";
import { motion } from "framer-motion";
import { Clock, Lock, ShieldAlert } from "lucide-react";
import { usd } from "@/lib/format";
import type { Position } from "@/lib/types";
import { dur, useNow } from "@/lib/useNow";

/** How long to keep an open trade: the rule, the next stop update, and the typical holding window. */
export function HoldGuide({ p }: { p: Position }) {
  const now = useNow();
  if (!now) return null;
  const held = now - p.opened;
  const typical = p.hold_median_h * 3600, review = p.hold_p90_h * 3600;
  const frac = Math.min(1, held / review), typFrac = Math.min(1, typical / review);
  const toStop = p.next_stop_update - now, toReview = p.review_by - now;
  const phase = held < typical ? "early" : held < review ? "mature" : "long";
  return (
    <div className="rounded-2xl bg-soft p-3.5 text-[13px]">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
        <span className="font-extrabold">Keep it open until the stop is hit</span>
        <span className="num flex items-center gap-1 text-body"><Clock size={13} />Next stop update in <b className="text-ink">{dur(toStop)}</b></span>
        {p.locked_in ? <span className="flex items-center gap-1 font-bold text-gain"><Lock size={13} />Stop is past entry: profit locked</span>
          : <span className="num flex items-center gap-1 text-loss"><ShieldAlert size={13} />Max loss if stopped now: {usd(p.risk_to_stop)} USDT</span>}
      </div>
      <div className="relative mt-3 h-2.5 rounded-full bg-line">
        <motion.div className={`absolute inset-y-0 left-0 rounded-full ${phase === "long" ? "bg-info" : "bg-lime-deep"}`}
          initial={{ width: 0 }} animate={{ width: `${frac * 100}%` }} transition={{ duration: 0.8, ease: "easeOut" }} />
        <div className="absolute -top-1 h-4.5 w-0.5 bg-ink" style={{ left: `${typFrac * 100}%`, height: 18 }} title="Typical exit" />
      </div>
      <div className="num mt-1.5 flex justify-between text-[11px] text-muted">
        <span>Held {dur(held)}</span>
        <span>Typical {p.sleeve}-bar trade: {(p.hold_median_h / 24).toFixed(1)} days</span>
        <span>{toReview > 0 ? <>Review in <b className="text-ink">{dur(toReview)}</b></> : <b className="text-info">Past review time</b>}</span>
      </div>
      <p className="mt-2 text-xs leading-relaxed text-body">
        {phase === "early" && `Still young. Half of past ${p.sleeve}-bar trades closed within ${(p.hold_median_h / 24).toFixed(1)} days; let the stop do the work.`}
        {phase === "mature" && `Past the typical exit. This is where the big winners come from: keep moving the stop at every 4h close.`}
        {phase === "long" && `Longer than 90% of past ${p.sleeve}-bar trades. It's a strong trend: keep it, but check the stop is set on Binance and consider tightening only per the system.`}
        {p.hold_sample ? ` (based on ${p.hold_sample} past trades)` : ""}
      </p>
    </div>
  );
}

export function OrderExpiry({ expires }: { expires: number }) {
  const now = useNow();
  if (!now) return null;
  const left = expires - now;
  return <span className={`num text-xs font-bold ${left < 900 ? "text-loss" : "text-body"}`}>{left > 0 ? `Valid ${dur(left)} · cancel if not filled` : "Expired · cancel this order"}</span>;
}
