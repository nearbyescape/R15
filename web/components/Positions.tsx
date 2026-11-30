"use client";
import { AnimatePresence, motion, type Variants } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, Clock, Lock, Radar, ShieldAlert } from "lucide-react";
import { NAME } from "@/lib/config";
import { price, usd } from "@/lib/format";
import { liveView } from "@/lib/signalLive";
import type { ChartData, Order, Position, SignalEvent, Tick } from "@/lib/types";
import { dur, useNow } from "@/lib/useNow";
import { AnimatedNumber } from "./AnimatedNumber";
import { OrderExpiry } from "./HoldGuide";
import { PriceBar } from "./PriceBar";

const DRAW = { hidden: { pathLength: 0 }, show: { pathLength: 1 } } as unknown as Variants;
const TICKER: Record<string, string> = { BTC: "BTC", ETH: "ETH", GOLD: "XAU", SILVER: "XAG" };
const BADGE: Record<string, string> = { BTC: "bg-[#F7931A]", ETH: "bg-[#627EEA]", GOLD: "bg-[#C9A227]", SILVER: "bg-[#9BA3AF]" };

/** Price since entry (4h closes + the live price), with the entry and stop levels and the profit side shaded. */
function TradePath({ p, chart, live }: { p: Position; chart?: ChartData; live: number }) {
  const W = 400, H = 76;
  const closes = (chart?.candles ?? []).filter((c) => c.time >= p.opened - 4 * 3600).map((c) => c.close);
  const ys = [p.entry, ...closes, live];
  if (ys.length < 3) return null;
  const lo = Math.min(...ys, p.stop), hi = Math.max(...ys, p.stop), span = hi - lo || 1;
  const y = (v: number) => 6 + (1 - (v - lo) / span) * (H - 12);
  const x = (i: number) => (i / (ys.length - 1)) * W;
  const line = ys.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const good = p.r >= 0, col = good ? "rgb(var(--gain))" : "rgb(var(--loss))", id = `tp-${p.label.replace(":", "-")}`;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="h-[76px] w-full" aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" x2="0" y1={p.side === "LONG" ? "0" : "1"} y2={p.side === "LONG" ? "1" : "0"}>
          <stop offset="0%" stopColor={col} stopOpacity="0.28" /><stop offset="100%" stopColor={col} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`${line} L${W},${y(p.entry)} L0,${y(p.entry)} Z`} fill={`url(#${id})`} />
      <line x1="0" x2={W} y1={y(p.entry)} y2={y(p.entry)} stroke="rgb(var(--ink))" strokeOpacity="0.35" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
      <line x1="0" x2={W} y1={y(p.stop)} y2={y(p.stop)} stroke="rgb(var(--loss))" strokeOpacity="0.8" strokeDasharray="2 3" vectorEffect="non-scaling-stroke" />
      <motion.path d={line} fill="none" stroke={col} strokeWidth="2" vectorEffect="non-scaling-stroke" strokeLinejoin="round"
        variants={DRAW} initial="hidden" animate="show" transition={{ duration: 1 }} />
      <circle cx={W} cy={y(live)} r="3.5" fill={col} />
    </svg>
  );
}

function TradeCard({ p, chart, tick, i }: { p: Position; chart?: ChartData; tick?: Tick; i: number }) {
  const now = useNow();
  const long = p.side === "LONG", good = p.r >= 0;
  const v = liveView({ type: "FILLED", ts: 0, asset: p.asset, label: p.label, title: "", body: "", side: p.side } as SignalEvent, [p], [], tick?.price);
  const held = now ? now - p.opened : 0, typical = p.hold_median_h * 3600, review = p.hold_p90_h * 3600;
  const heldFrac = review ? Math.min(1, held / review) : 0, typFrac = review ? Math.min(1, typical / review) : 0;
  return (
    <motion.article layout initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.96 }}
      transition={{ type: "spring", stiffness: 320, damping: 30, delay: Math.min(i, 6) * 0.04 }}
      className={`relative overflow-hidden rounded-[20px] border bg-card ${good ? "border-gain/25" : "border-loss/25"}`}>
      <div className={`absolute inset-x-0 top-0 h-1 ${good ? "bg-gain" : "bg-loss"}`} style={{ opacity: 0.7 }} />
      <div className="flex items-start gap-3 px-4 pt-4">
        <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-full text-[11px] font-extrabold text-white ${BADGE[p.asset] ?? "bg-ink"}`}>{TICKER[p.asset] ?? p.asset}</span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-2">
            <span className="text-[15px] font-extrabold">{NAME[p.asset]}</span>
            <span className={`pill flex items-center gap-0.5 px-2 py-0.5 text-[11px] font-extrabold ${long ? "bg-gain-soft text-gain" : "bg-loss-soft text-loss"}`}>
              {long ? <ArrowUpRight size={12} /> : <ArrowDownRight size={12} />}{p.side}</span>
          </div>
          <div className="text-xs font-semibold text-muted">{p.sleeve}-bar · opened {now ? dur(held).split(" ").slice(0, 2).join(" ") : ""} ago</div>
        </div>
        <div className="text-right">
          <div className={`num text-2xl font-extrabold leading-none tracking-tight ${good ? "text-gain" : "text-loss"}`}>{p.r >= 0 ? "+" : ""}{p.r.toFixed(2)}R</div>
          <AnimatedNumber value={p.pnl} format={(x) => `${x >= 0 ? "+" : ""}${usd(x)} USDT`} flash={false} className={`num text-xs font-bold ${good ? "text-gain" : "text-loss"}`} />
        </div>
      </div>
      <div className="mt-2 px-1"><TradePath p={p} chart={chart} live={tick?.price ?? p.mark} /></div>
      <div className="num grid grid-cols-4 gap-2 px-4 text-[12px]">
        <div><div className="text-[10px] font-bold uppercase tracking-wider text-muted">Entry</div><div className="font-bold">{price(p.entry, p.asset)}</div></div>
        <div><div className="text-[10px] font-bold uppercase tracking-wider text-muted">Live</div>
          <AnimatedNumber value={tick?.price ?? p.mark} format={(x) => price(x, p.asset)} className="font-extrabold" /></div>
        <div><div className="text-[10px] font-bold uppercase tracking-wider text-muted">Stop</div><div className="font-bold text-loss">{price(p.stop, p.asset)}</div></div>
        <div className="text-right"><div className="text-[10px] font-bold uppercase tracking-wider text-muted">Size</div><div className="font-bold">{p.qty.toFixed(4)}</div></div>
      </div>
      <div className="px-4 pt-1"><PriceBar v={v} asset={p.asset} compact legend={false} /></div>
      <div className="mt-3 border-t border-line bg-soft/50 px-4 py-3">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] font-semibold">
          <span className="num flex items-center gap-1 text-body"><Clock size={13} />stop update in <b className="text-ink">{now ? dur(p.next_stop_update - now) : "—"}</b></span>
          {p.locked_in ? <span className="flex items-center gap-1 text-gain"><Lock size={13} />profit locked</span>
            : <span className="num flex items-center gap-1 text-loss"><ShieldAlert size={13} />max loss {usd(p.risk_to_stop)}</span>}
        </div>
        <div className="relative mt-2 h-1.5 rounded-full bg-line" title="Time held vs. past trades of this sleeve">
          <motion.div className={`absolute inset-y-0 left-0 rounded-full ${held > review ? "bg-info" : "bg-lime-deep"}`} initial={{ width: 0 }} animate={{ width: `${heldFrac * 100}%` }} transition={{ duration: 0.8 }} />
          <div className="absolute -top-1 h-3.5 w-0.5 rounded bg-ink" style={{ left: `${typFrac * 100}%` }} />
        </div>
        <div className="num mt-1 flex justify-between text-[11px] text-muted">
          <span>held {now ? dur(held).split(" ").slice(0, 2).join(" ") : "—"}</span>
          <span>typical {(p.hold_median_h / 24).toFixed(1)}d</span>
          <span>{now && p.review_by - now > 0 ? `review in ${dur(p.review_by - now).split(" ").slice(0, 2).join(" ")}` : "past review time"}</span>
        </div>
        <p className="mt-1.5 text-[11.5px] leading-snug text-body">
          {held < typical ? "Still young: let the stop do the work." : held < review ? "Past the typical exit: this is where the big winners come from." : "A long, strong trend: keep it, and make sure the stop is set on Binance."}
          {" "}Keep it open until the stop is hit.
        </p>
      </div>
    </motion.article>
  );
}

export function Positions({ positions, orders, charts, ticks }: { positions: Position[]; orders: Order[]; charts: Record<string, ChartData>; ticks: Record<string, Tick> }) {
  const total = positions.reduce((s, p) => s + p.pnl, 0);
  const locked = positions.filter((p) => p.locked_in).length;
  const atRisk = positions.reduce((s, p) => s + (p.locked_in ? 0 : p.risk_to_stop), 0);
  return (
    <section id="positions" className="card overflow-hidden">
      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-line px-5 py-4">
        <div>
          <h2 className="text-[17px] font-extrabold">Open positions</h2>
          <div className="mt-1 flex flex-wrap gap-1.5 text-[11px] font-bold">
            <span className="pill bg-soft px-2.5 py-1 text-body">{positions.length} open</span>
            {locked > 0 && <span className="pill flex items-center gap-1 bg-gain-soft px-2.5 py-1 text-gain"><Lock size={11} />{locked} profit-locked</span>}
            {atRisk > 0 ? <span className="pill bg-loss-soft px-2.5 py-1 text-loss">{usd(atRisk)} USDT at risk</span>
              : positions.length ? <span className="pill bg-gain-soft px-2.5 py-1 text-gain">no capital at risk</span> : null}
          </div>
        </div>
        <div className="text-right">
          <div className="text-[11px] font-bold uppercase tracking-wider text-muted">Open P&L</div>
          <AnimatedNumber value={total} format={(v) => `${v >= 0 ? "+" : ""}${usd(v)} USDT`} className={`text-xl font-extrabold ${total >= 0 ? "text-gain" : "text-loss"}`} flash={false} />
        </div>
      </div>
      {orders.length > 0 && (
        <div className="grid gap-2 border-b border-line bg-lime/10 p-3 sm:grid-cols-2">
          {orders.map((o) => {
            const live = ticks[o.asset]?.price, away = live ? (100 * (o.side === "LONG" ? live - o.price : o.price - live)) / o.price : null;
            return (
              <motion.div key={o.label} initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} className="rounded-2xl border border-lime-deep/50 bg-card p-3.5 text-[13px]">
                <div className="flex items-center gap-2">
                  <span className="pill bg-lime px-2.5 py-0.5 text-[11px] font-extrabold text-[#121319]">Place order</span>
                  <span className={`font-extrabold ${o.side === "LONG" ? "text-gain" : "text-loss"}`}>{o.side}</span>
                  <span className="font-extrabold">{NAME[o.asset]}</span>
                  <span className="ml-auto"><OrderExpiry expires={o.expires} /></span>
                </div>
                <div className="num mt-2 grid grid-cols-4 gap-2">
                  {[["Limit", price(o.price, o.asset)], ["Stop", price(o.stop, o.asset)], ["Size", o.qty.toFixed(4)], ["Risk", usd(o.risk_usdt)]].map(([k, val]) => (
                    <div key={k}><div className="text-[10px] font-bold uppercase tracking-wider text-muted">{k}</div><div className={`font-bold ${k === "Stop" ? "text-loss" : ""}`}>{val}</div></div>
                  ))}
                </div>
                {away != null && <div className="num mt-1.5 text-[11px] font-semibold text-muted">{away > 0 ? `price ${away.toFixed(2)}% away from the limit` : "price is at the limit · should fill"}</div>}
              </motion.div>
            );
          })}
        </div>
      )}
      <div className="grid gap-3 p-3 md:grid-cols-2">
        <AnimatePresence initial={false}>
          {positions.map((p, i) => <TradeCard key={p.label} p={p} chart={charts[p.asset]} tick={ticks[p.asset]} i={i} />)}
        </AnimatePresence>
      </div>
      {!positions.length && (
        <div className="mx-3 mb-3 grid place-items-center rounded-2xl bg-soft px-6 py-12 text-center">
          <span className="grid h-12 w-12 place-items-center rounded-full bg-card text-muted"><Radar size={22} /></span>
          <p className="mt-3 text-sm font-extrabold">No open trades</p>
          <p className="mt-1 max-w-xs text-xs text-muted">KorouX is watching BTC, ETH, Gold and Silver. A trade opens when a 4h close breaks out; you'll get the order here and on your phone.</p>
        </div>
      )}
    </section>
  );
}
