"use client";
import { motion } from "framer-motion";
import { price } from "@/lib/format";
import { barGeometry, fmtR, LiveView } from "@/lib/signalLive";

/**
 * The trade on one bar, measured in R (1R = the risk at entry). Risk is always on the left, profit on the
 * right (shorts are mirrored): pink = what the initial stop risked, green = profit, darker green = profit the
 * stop has already locked in. Ticks mark every R of profit.
 */
export function PriceBar({ v, asset, compact = false, legend = true }: { v: LiveView; asset: string; compact?: boolean; legend?: boolean }) {
  const b = barGeometry(v);
  if (!b) return null;
  const { pct } = b;
  const dot = v.kind === "open" ? (b.nowR! >= 0 ? "bg-gain" : "bg-loss") : "bg-ink";
  const entryWord = v.kind === "order" || (v.kind === "gone" && v.exit == null && v.risk == null) ? "Limit" : "Entry";
  return (
    <div className={compact ? "mt-2.5" : "mt-2"}>
      <div className="relative h-2.5 rounded-full bg-gain/15">
        <div className="absolute inset-y-0 left-0 rounded-l-full bg-loss/10" style={{ width: `${pct(-1)}%` }} />
        <div className="absolute inset-y-0 bg-loss/25" style={{ left: `${pct(-1)}%`, width: `${pct(0) - pct(-1)}%` }} />
        {b.locked && <div className="absolute inset-y-0 bg-gain/45" style={{ left: `${pct(0)}%`, width: `${pct(b.stopR) - pct(0)}%` }} />}
        {b.rs.map((k) => <div key={k} className="absolute inset-y-0 w-px bg-gain/60" style={{ left: `${pct(k)}%` }} />)}
        <div className="absolute -inset-y-1 w-0.5 -translate-x-1/2 rounded bg-loss" style={{ left: `${pct(b.stopR)}%` }} title="Stop" />
        <div className="absolute -inset-y-1 w-0.5 -translate-x-1/2 rounded bg-ink" style={{ left: `${pct(0)}%` }} title={entryWord} />
        {b.exitR != null && <div className={`absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-card ${(v.r ?? b.exitR) >= 0 ? "bg-gain" : "bg-loss"}`}
          style={{ left: `${pct(b.exitR)}%` }} />}
        {b.nowR != null && (
          <motion.div className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2" initial={false} animate={{ left: `${pct(b.nowR)}%` }}
            transition={{ type: "spring", stiffness: 220, damping: 26 }}>
            <span className={`absolute inset-0 animate-ping rounded-full opacity-40 ${dot}`} />
            <span className={`relative block h-3.5 w-3.5 rounded-full border-2 border-card ${dot}`} />
          </motion.div>
        )}
      </div>
      <div className="mt-1 flex justify-between text-[9.5px] font-bold uppercase tracking-wider text-muted/80"><span>← risk</span><span>profit →</span></div>
      {legend && <div className="num mt-0.5 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] font-semibold">
        <span className="flex items-center gap-1 text-loss"><i className="inline-block h-2.5 w-0.5 rounded bg-loss" />Stop {price(v.stop, asset)}
          {b.locked ? <span className="text-gain">(locks {fmtR(b.stopR)})</span> : null}</span>
        <span className="flex items-center gap-1 text-ink"><i className="inline-block h-2.5 w-0.5 rounded bg-ink" />{entryWord} {price(v.entry, asset)}</span>
        {b.nowR != null && <span className={`flex items-center gap-1 ${b.nowR >= 0 ? "text-gain" : "text-loss"}`}><i className={`inline-block h-2 w-2 rounded-full ${dot}`} />
          Now {price(v.now, asset)}{v.kind === "open" ? ` (${fmtR(b.nowR)})` : ""}</span>}
        {b.exitR != null && <span className={`flex items-center gap-1 ${b.exitR >= 0 ? "text-gain" : "text-loss"}`}><i className={`inline-block h-2 w-2 rounded-full ${b.exitR >= 0 ? "bg-gain" : "bg-loss"}`} />
          Exit {price(v.exit, asset)}</span>}
        {!compact && <span className="text-muted">· ticks every {b.step}R</span>}
      </div>}
    </div>
  );
}
