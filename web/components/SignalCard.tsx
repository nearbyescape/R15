"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, CandlestickChart, Check, Copy, Info, X } from "lucide-react";
import { useEffect, useState } from "react";
import { NAME } from "@/lib/config";
import { signalInfo } from "@/lib/signalInfo";
import { liveView } from "@/lib/signalLive";
import type { Order, Position, SignalEvent, Tick } from "@/lib/types";
import { PriceBar } from "./PriceBar";
import { META } from "./SignalFeed";

/** Opens the chart on this market (LiveChart listens) and scrolls to it. */
export const showOnChart = (asset: string) => {
  window.dispatchEvent(new CustomEvent("kx:chart", { detail: asset }));
  document.getElementById("chart")?.scrollIntoView({ behavior: "smooth", block: "start" });
};

export function SignalCard({ signal, positions, orders, ticks, onClose }: {
  signal: SignalEvent | null; positions: Position[]; orders: Order[]; ticks: Record<string, Tick>; onClose: () => void;
}) {
  const [copied, setCopied] = useState("");
  useEffect(() => {
    if (!signal) return;
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [signal, onClose]);
  const copy = (v: string, k: string) => { navigator.clipboard?.writeText(v).catch(() => undefined); setCopied(k); setTimeout(() => setCopied(""), 1200); };
  const info = signal ? signalInfo(signal, positions, orders) : null;
  const v = signal ? liveView(signal, positions, orders, ticks[signal.asset]?.price) : null;
  const m = signal ? META[signal.type] ?? META.TEST : null;
  const long = signal?.side === "LONG";
  return (
    <AnimatePresence>
      {signal && info && m && (
        <motion.div className="fixed inset-0 z-50 grid place-items-end bg-black/40 backdrop-blur-sm sm:place-items-center" initial={{ opacity: 0 }}
          animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
          <motion.div role="dialog" aria-label={info.headline} onClick={(e) => e.stopPropagation()}
            initial={{ y: 60, opacity: 0, scale: 0.97 }} animate={{ y: 0, opacity: 1, scale: 1 }} exit={{ y: 40, opacity: 0 }}
            transition={{ type: "spring", stiffness: 320, damping: 30 }}
            className="scroll-thin max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-[28px] bg-card sm:rounded-[28px]">
            <div className={`relative px-6 pb-5 pt-6 ${signal.type === "ORDER" ? "bg-lime/50" : "bg-soft"}`}>
              <div className="flex items-center gap-2">
                <span className={`pill flex items-center gap-1 px-2.5 py-1 text-[11px] font-extrabold ${m.cls}`}>{m.icon}{m.label}</span>
                {signal.side && <span className={`flex items-center text-xs font-extrabold ${long ? "text-gain" : "text-loss"}`}>
                  {long ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}{signal.side}</span>}
                <span className="text-xs font-bold text-body">{NAME[signal.asset] ?? signal.asset}</span>
                <button onClick={onClose} aria-label="Close" className="ml-auto grid h-9 w-9 place-items-center rounded-full bg-card/80"><X size={16} /></button>
              </div>
              <h2 className="mt-3 text-[22px] font-extrabold leading-tight">{info.headline}</h2>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs font-semibold text-body">
                <span>{new Date(signal.ts).toLocaleString([], { dateStyle: "medium", timeStyle: "medium" })}</span>
                {info.status.text && <span className={`pill px-2 py-0.5 font-extrabold ${info.status.tone === "live" ? "bg-[#121319] text-lime"
                  : info.status.tone === "done" ? "bg-card text-ink" : "bg-card text-muted"}`}>{info.status.text}</span>}
              </div>
            </div>

            <div className="px-6 py-5">
              {v && v.kind !== "none" && (
                <div className="mb-5 rounded-2xl border border-line p-4">
                  <div className="flex items-center justify-between text-[11px] font-extrabold uppercase tracking-wider text-muted">
                    <span>{v.kind === "closed" ? "How it ended" : "Live"}</span>
                    {v.now != null && <span className="num normal-case tracking-normal text-ink">{ticks[signal.asset] ? `${ticks[signal.asset].latency} ms` : ""}</span>}
                  </div>
                  <div className={`num mt-1 text-sm font-extrabold ${v.tone === "gain" ? "text-gain" : v.tone === "loss" ? "text-loss" : v.tone === "muted" ? "text-muted" : "text-ink"}`}>
                    {v.note}{v.kind === "open" && v.pnl != null ? ` · ${v.pnl >= 0 ? "+" : ""}${v.pnl.toFixed(2)} USDT` : ""}
                  </div>
                  <PriceBar v={v} asset={signal.asset} />
                </div>
              )}
              <h3 className="text-[11px] font-extrabold uppercase tracking-wider text-muted">What to do</h3>
              <ol className="mt-2 space-y-2">
                {info.steps.map((t, i) => (
                  <motion.li key={i} initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 + i * 0.05 }} className="flex gap-3 text-sm">
                    <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-[#121319] text-[11px] font-extrabold text-lime">{i + 1}</span>
                    <span className="num pt-0.5 leading-snug">{t}</span>
                  </motion.li>
                ))}
              </ol>

              {!!info.rows.length && <div className="mt-5 grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-line bg-line">
                {info.rows.map((r) => (
                  <div key={r.label} className="bg-card px-3.5 py-2.5">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-muted">{r.label}</div>
                    <div className="flex items-center gap-1.5">
                      <span className={`num text-sm font-extrabold ${r.tone === "gain" ? "text-gain" : r.tone === "loss" ? "text-loss" : ""}`}>{r.value}</span>
                      {r.copy && <button onClick={() => copy(r.copy!, r.label)} aria-label={`Copy ${r.label}`} className="text-muted hover:text-ink">
                        {copied === r.label ? <Check size={13} className="text-gain" /> : <Copy size={13} />}</button>}
                    </div>
                  </div>
                ))}
              </div>}

              <div className="mt-5 flex gap-3 rounded-2xl bg-soft p-4">
                <Info size={16} className="mt-0.5 shrink-0 text-muted" />
                <p className="text-[13px] leading-relaxed text-body"><b className="text-ink">Why: </b>{info.why}</p>
              </div>
              <div className="mt-5 flex gap-2">
                <button onClick={() => { onClose(); showOnChart(signal.asset); }}
                  className="pill flex flex-1 items-center justify-center gap-2 bg-[#121319] px-5 py-3 text-sm font-extrabold text-white">
                  <CandlestickChart size={16} />See it on the chart</button>
                <button onClick={onClose} className="pill bg-soft px-5 py-3 text-sm font-extrabold">Close</button>
              </div>
              <p className="mt-3 text-center text-[11px] text-muted">Sizes are scaled to your capital. Signal #{signal.id ?? "—"} · {signal.label}</p>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
