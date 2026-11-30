"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, ChevronRight, CircleCheck, MoveVertical, Radar, Send, XCircle } from "lucide-react";
import { useMemo, useState } from "react";
import { send } from "@/lib/api";
import { ASSETS, BAR_SECONDS, NAME } from "@/lib/config";
import { ago, clockMs, price } from "@/lib/format";
import { liveView, nextTrigger } from "@/lib/signalLive";
import type { ChartData, Order, Position, SignalEvent, Tick } from "@/lib/types";
import { dur, useNow } from "@/lib/useNow";
import { PriceBar } from "./PriceBar";
import { SignalCard } from "./SignalCard";

export const META: Record<string, { label: string; cls: string; icon: React.ReactNode }> = {
  ORDER: { label: "New order", cls: "bg-lime text-[#121319]", icon: <Send size={14} /> },
  FILLED: { label: "Filled", cls: "bg-gain-soft text-gain", icon: <CircleCheck size={14} /> },
  STOP_MOVE: { label: "Move stop", cls: "bg-soft text-ink", icon: <MoveVertical size={14} /> },
  CLOSED: { label: "Closed", cls: "bg-[#121319] text-white", icon: <XCircle size={14} /> },
  TEST: { label: "Test", cls: "bg-soft text-body", icon: <Send size={14} /> },
};
const TABS = [["all", "All"], ["action", "To act on"], ["open", "Open trades"], ["closed", "Closed"]] as const;
type Tab = (typeof TABS)[number][0];
const TONE = { gain: "text-gain", loss: "text-loss", muted: "text-muted", ink: "text-ink" };

/** How close every market is to its next signal, live. */
function NextSignals({ charts, ticks, now }: { charts: Record<string, ChartData>; ticks: Record<string, Tick>; now: number }) {
  const close = now ? Math.ceil(now / BAR_SECONDS) * BAR_SECONDS - now : 0;
  return (
    <div className="border-b border-line px-4 pb-3.5 pt-3">
      <div className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wider text-muted">
        <Radar size={13} /> Next signals <span className="ml-auto normal-case tracking-normal">4h close in <span className="num text-ink">{now ? dur(close) : "—"}</span></span>
      </div>
      <div className="mt-2 space-y-2">
        {ASSETS.map((a) => {
          const tr = nextTrigger(a, charts[a], ticks[a]?.price ?? charts[a]?.candles.at(-1)?.close);
          if (!tr) return <div key={a} className="h-7 rounded-lg skeleton" />;
          const fill = tr.crossed ? 1 : Math.max(0.04, 1 - Math.min(tr.dist, 3) / 3);       // full at the level, empty 3% away
          const hot = tr.crossed || tr.dist < 0.5;
          return (
            <div key={a} className="grid grid-cols-[64px_1fr] items-center gap-3">
              <div className="leading-tight">
                <div className="text-[13px] font-extrabold">{a}</div>
                <div className="num text-[10.5px] font-semibold text-muted">{price(tr.price, a)}</div>
              </div>
              <div>
                <div className="relative h-2 overflow-hidden rounded-full bg-soft">
                  <motion.div className={`absolute inset-y-0 left-0 rounded-full ${tr.crossed ? "bg-lime" : tr.up ? "bg-gain/70" : "bg-loss/70"}`}
                    animate={{ width: `${fill * 100}%` }} transition={{ type: "spring", stiffness: 160, damping: 24 }} />
                  {hot && <span className="absolute inset-y-0 right-0 w-1.5 animate-pulse rounded-full bg-lime" />}
                </div>
                <div className="num mt-1 flex items-center gap-1 text-[10.5px] font-semibold text-body">
                  {tr.up ? <ArrowUpRight size={12} className="text-gain" /> : <ArrowDownRight size={12} className="text-loss" />}
                  {tr.crossed
                    ? <span className="font-extrabold text-ink">Beyond the {tr.n}-bar {tr.up ? "high" : "low"} {price(tr.level, a)}: {tr.up ? "long" : "short"} signal if the 4h closes here</span>
                    : <span>{tr.dist.toFixed(2)}% to the {tr.n}-bar {tr.up ? "breakout" : "breakdown"} at {price(tr.level, a)} · {tr.up ? "uptrend, longs only" : "downtrend, shorts only"}</span>}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function SignalFeed({ signals, positions, orders, ticks, charts }: {
  signals: SignalEvent[]; positions: Position[]; orders: Order[]; ticks: Record<string, Tick>; charts: Record<string, ChartData>;
}) {
  const [open, setOpen] = useState<SignalEvent | null>(null);
  const [tab, setTab] = useState<Tab>("all");
  const now = useNow(1000);
  const rows = useMemo(() => signals.map((s) => ({ s, v: liveView(s, positions, orders, ticks[s.asset]?.price) })), [signals, positions, orders, ticks]);
  const shown = rows.filter(({ s, v }) => tab === "all" || (tab === "action" ? v.kind === "order" || (s.type === "STOP_MOVE" && v.kind === "open")
    : tab === "open" ? v.kind === "open" && s.type !== "STOP_MOVE" : s.type === "CLOSED"));
  // one row per open trade in "Open trades": the newest signal of each
  const dedup = tab === "open" ? shown.filter((r, i) => shown.findIndex((x) => x.s.label === r.s.label) === i) : shown;
  const counts = { action: rows.filter(({ s, v }) => v.kind === "order" || (s.type === "STOP_MOVE" && v.kind === "open")).length };
  return (
    <section id="signals" className="card flex flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-5 py-4">
        <div>
          <h2 className="text-[17px] font-extrabold">Signals</h2>
          <p className="text-xs text-muted">{positions.length} open · {orders.length} pending · tap any signal for the full card</p>
        </div>
        <button onClick={() => send("/api/push/test", "POST").catch(() => undefined)}
          className="pill bg-soft px-3 py-1.5 text-xs font-bold text-body transition hover:bg-line">Send test alert</button>
      </div>
      <NextSignals charts={charts} ticks={ticks} now={now} />
      <div className="flex gap-1 overflow-x-auto px-3 pt-3">
        {TABS.map(([k, l]) => (
          <button key={k} onClick={() => setTab(k)} className="relative shrink-0 rounded-full px-3 py-1.5 text-xs font-extrabold">
            {tab === k && <motion.span layoutId="sigTab" className="absolute inset-0 rounded-full bg-[#121319]" transition={{ type: "spring", stiffness: 400, damping: 32 }} />}
            <span className={`relative ${tab === k ? "text-white" : "text-body"}`}>{l}{k === "action" && counts.action ? ` · ${counts.action}` : ""}</span>
          </button>
        ))}
      </div>
      <div className="scroll-thin max-h-[560px] space-y-2 overflow-y-auto p-3">
        <AnimatePresence initial={false}>
          {dedup.map(({ s, v }, i) => {
            const m = META[s.type] ?? META.TEST;
            const long = (s.side ?? "").startsWith("L");
            return (
              <motion.article key={`${s.id ?? s.ts}-${s.label}`} layout initial={{ opacity: 0, x: 40, scale: 0.96 }}
                animate={{ opacity: 1, x: 0, scale: 1 }} exit={{ opacity: 0, x: -20 }}
                transition={{ type: "spring", stiffness: 380, damping: 30, delay: Math.min(i, 6) * 0.03 }}
                whileHover={{ y: -2 }} whileTap={{ scale: 0.985 }} onClick={() => setOpen(s)} role="button" tabIndex={0}
                onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && setOpen(s)} aria-label={`Open signal: ${s.title}`}
                className={`group cursor-pointer rounded-2xl border p-3.5 transition-shadow hover:shadow-card focus:outline-none focus-visible:ring-2 focus-visible:ring-ink ${
                  v.kind === "order" ? "border-lime-deep/60 bg-lime/10" : "border-line"} ${v.kind === "gone" ? "opacity-70" : ""}`}>
                <div className="flex items-center gap-2">
                  <span className={`pill flex items-center gap-1 px-2.5 py-1 text-[11px] font-extrabold ${m.cls}`}>{m.icon}{m.label}</span>
                  {s.side && <span className={`flex items-center text-xs font-extrabold ${long ? "text-gain" : "text-loss"}`}>
                    {long ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}{s.side}</span>}
                  <span className="text-xs font-bold text-muted">{NAME[s.asset] ?? s.asset}{s.sleeve ? ` · ${s.sleeve}-bar` : ""}</span>
                  <span className="num ml-auto text-right text-[11px] font-semibold leading-tight text-muted" title={clockMs(s.ts)}>{now ? ago(s.ts / 1000) : ""}</span>
                </div>
                <h3 className="mt-2 text-[15px] font-extrabold leading-snug">{s.title}</h3>
                {v.note && <div className={`num mt-0.5 flex items-center gap-1.5 text-[12.5px] font-bold ${TONE[v.tone]}`}>
                  {(v.kind === "open" || v.kind === "order") && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />}
                  {v.note}{v.kind === "open" && v.pnl != null ? ` · ${v.pnl >= 0 ? "+" : ""}${v.pnl.toFixed(2)} USDT` : ""}</div>}
                <PriceBar v={v} asset={s.asset} compact />
                <div className="mt-2 flex items-end gap-2">
                  <p className="num flex-1 text-[12px] leading-snug text-muted">{s.body}</p>
                  <ChevronRight size={16} className="shrink-0 text-muted transition group-hover:translate-x-0.5 group-hover:text-ink" />
                </div>
              </motion.article>
            );
          })}
        </AnimatePresence>
        {!dedup.length && (
          <div className="grid place-items-center rounded-2xl bg-soft px-6 py-10 text-center">
            <p className="text-sm font-bold">{tab === "all" ? "No signals yet" : "Nothing here right now"}</p>
            <p className="mt-1 text-xs text-muted">New orders appear here within seconds of a 4h close. The bars above show how close each market is.</p>
          </div>
        )}
      </div>
      <SignalCard signal={open} positions={positions} orders={orders} ticks={ticks} onClose={() => setOpen(null)} />
    </section>
  );
}
