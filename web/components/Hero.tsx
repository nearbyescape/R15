"use client";
import { motion } from "framer-motion";
import { BAR_SECONDS } from "@/lib/config";
import { pct, usd } from "@/lib/format";
import type { Order, Overview, Performance, Position } from "@/lib/types";
import { dur, useNow } from "@/lib/useNow";
import { AnimatedNumber } from "./AnimatedNumber";

/** A minimal status strip: what matters right now, in one line. */
export function Hero({ overview, perf, positions, orders }: { overview: Overview | null; perf: Performance | null; positions: Position[]; orders: Order[] }) {
  const now = useNow(250);
  const next = now ? Math.ceil(now / BAR_SECONDS) * BAR_SECONDS : 0;
  const frac = now ? 1 - (next - now) / BAR_SECONDS : 0;
  const pnl = positions.reduce((s, p) => s + p.pnl, 0);
  const r = positions.reduce((s, p) => s + p.r, 0);
  const since = overview?.paper_start ? new Date(overview.paper_start * 1000).toLocaleDateString([], { day: "numeric", month: "short" }) : null;
  const cell = "min-w-0 bg-card px-5 py-4 sm:px-6";
  const label = "flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-muted";
  return (
    <motion.section initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="card relative overflow-hidden">
      <div className="grid grid-cols-2 gap-px bg-line lg:grid-cols-4">
        <div className={cell}>
          <div className={label}><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-gain" />Open P&L</div>
          <AnimatedNumber value={pnl} format={(v) => `${v >= 0 ? "+" : ""}${usd(v)}`} flash={false}
            className={`mt-1 block text-[26px] font-extrabold leading-tight tracking-tight ${pnl >= 0 ? "text-gain" : "text-loss"}`} />
          <div className="num text-xs font-semibold text-muted">USDT · {r >= 0 ? "+" : ""}{r.toFixed(2)}R across {positions.length} trade{positions.length === 1 ? "" : "s"}</div>
        </div>
        <div className={cell}>
          <div className={label}>Return{since ? ` since ${since}` : ""}</div>
          <div className={`num mt-1 text-[26px] font-extrabold leading-tight tracking-tight ${(perf?.return_pct ?? 0) >= 0 ? "text-ink" : "text-loss"}`}>{perf ? pct(perf.return_pct) : "—"}</div>
          <div className="num text-xs font-semibold text-muted">paper account · {perf ? `${perf.trades} closed` : "—"}</div>
        </div>
        <div className={cell}>
          <div className={label}>Trades</div>
          <div className="mt-1 text-[26px] font-extrabold leading-tight tracking-tight">{positions.length}<span className="text-muted"> open</span></div>
          <div className="text-xs font-semibold text-muted">{orders.length ? <span className="text-lime-deep">{orders.length} order{orders.length > 1 ? "s" : ""} to place</span> : "no orders pending"}</div>
        </div>
        <div className={cell}>
          <div className={label}>Next 4h close</div>
          <div className="num mt-1 text-[26px] font-extrabold leading-tight tracking-tight">{now ? dur(next - now) : "—"}</div>
          <div className="text-xs font-semibold text-muted">engine scans BTC · ETH · Gold · Silver</div>
        </div>
      </div>
      <div className="h-[3px] w-full bg-soft" aria-hidden>
        <div className="h-full bg-lime-deep transition-[width] duration-300 ease-linear" style={{ width: `${frac * 100}%` }} />
      </div>
    </motion.section>
  );
}
