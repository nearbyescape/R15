"use client";
import { motion } from "framer-motion";
import { CheckCircle2, AlertTriangle, XCircle, Rocket } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { get } from "@/lib/api";

interface Item { name: string; status: "ok" | "warn" | "fail"; detail: string }
interface Check { what: string; live: number | null; range: [number, number]; ok: boolean }
interface Range { p10: number; median: number; p90: number }
interface Promise_ {
  available: boolean; days?: number; trades?: number; trades_per_week?: number | null; return_pct?: number;
  worst_fall_pct?: number; win_rate_pct?: number | null; checks?: Check[]; status?: "ok" | "watch";
  expected?: { trades_per_week: Range; return_4w_pct: Range; win_rate_4w_pct: Range; max_dd_pct: number; cagr_pct: number;
    win_rate_pct: number; trades_per_week_avg: number; from: string; to: string };
}
interface Health { items: Item[]; promise: Promise_ | null; ok: boolean }

const ICON = { ok: <CheckCircle2 size={16} className="text-gain" />, warn: <AlertTriangle size={16} className="text-amber-500" />,
  fail: <XCircle size={16} className="text-loss" /> };
const f = (v: number | null | undefined, d = 1, s = "") => (v == null ? "—" : `${v.toFixed(d)}${s}`);
const sp = (v: number | null | undefined, d = 2) => (v == null ? "—" : `${v >= 0 ? "+" : ""}${v.toFixed(d)}%`);

/** Go-live checklist (every link of the signal chain) and the live account against what the tests promised. */
export function GoLiveCard() {
  const [h, setH] = useState<Health | null>(null);
  const load = useCallback(() => get<Health>("/api/admin/health").then(setH).catch(() => undefined), []);
  useEffect(() => { load(); const t = setInterval(load, 30_000); return () => clearInterval(t); }, [load]);
  if (!h) return null;
  const fails = h.items.filter((i) => i.status === "fail").length, warns = h.items.filter((i) => i.status === "warn").length;
  const p = h.promise, e = p?.expected;
  return (
    <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }} className="card p-6">
      <div className="flex flex-wrap items-center gap-2">
        <Rocket size={18} className="text-lime-deep" />
        <h2 className="text-xl font-extrabold">Go-live status</h2>
        <span className={`pill px-2.5 py-1 text-[11px] font-extrabold ${fails ? "bg-loss-soft text-loss" : warns ? "bg-amber-500/15 text-amber-600" : "bg-lime text-[#121319]"}`}>
          {fails ? `${fails} BLOCKING` : warns ? `READY · ${warns} TO CHECK` : "ALL GREEN"}</span>
      </div>
      <p className="mt-1 text-sm text-body">Every link from Binance to your phone, refreshed every 30 seconds.</p>
      <ul className="mt-4 divide-y divide-line">
        {h.items.map((i) => (
          <li key={i.name} className="flex items-start gap-3 py-2.5">
            <span className="mt-0.5">{ICON[i.status]}</span>
            <div className="min-w-0"><div className="text-sm font-bold">{i.name}</div><div className="break-words text-xs text-muted">{i.detail}</div></div>
          </li>))}
      </ul>

      {p?.available && e && (
        <div className="mt-6">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-extrabold">Is the system keeping its promise?</h3>
            <span className={`pill px-2.5 py-1 text-[11px] font-extrabold ${p.status === "watch" ? "bg-amber-500/15 text-amber-600" : "bg-soft text-body"}`}>
              {p.status === "watch" ? "WATCH" : "ON TRACK"}</span>
          </div>
          <p className="mt-1 text-xs text-muted">
            Live paper account since the fresh start ({f(p.days, 0)} days, {p.trades ?? 0} trades) against the tested system,
            {" "}{e.from} to {e.to}. Trend systems are lumpy: most weeks are small, a few big moves make the year.
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[["New trades / week", f(p.trades_per_week, 1), `usually ${e.trades_per_week.p10.toFixed(0)}–${e.trades_per_week.p90.toFixed(0)} · avg ${e.trades_per_week_avg.toFixed(1)}`],
              ["Return so far", sp(p.return_pct), `4 weeks: usually ${sp(e.return_4w_pct.p10, 1)} to ${sp(e.return_4w_pct.p90, 1)} · ~${e.cagr_pct.toFixed(0)}%/yr`],
              ["Worst fall", `${f(p.worst_fall_pct, 2)}%`, `tested worst ${e.max_dd_pct.toFixed(1)}%`],
              ["Win rate", f(p.win_rate_pct, 0, "%"), `tested ${e.win_rate_pct.toFixed(0)}% · big winners pay for small losses`]].map(([k, v, s]) => (
              <div key={k} className="rounded-2xl bg-soft p-3">
                <div className="text-[11px] font-bold uppercase tracking-wider text-muted">{k}</div>
                <div className="mt-1 text-lg font-extrabold">{v}</div>
                <div className="text-[11px] text-muted">{s}</div>
              </div>))}
          </div>
          {!!p.checks?.length && (
            <ul className="mt-3 space-y-1 text-xs">
              {p.checks.map((c) => (
                <li key={c.what} className="flex items-center gap-2">{c.ok ? ICON.ok : ICON.warn}
                  <span className="font-bold">{c.what}</span><span className="text-muted">within the tested range: {c.ok ? "yes" : "no, review"}</span></li>))}
            </ul>)}
          <p className="mt-2 text-[11px] text-muted">Trades per week is judged after 14 days and win rate after 20 trades; earlier numbers are too few to mean anything.</p>
        </div>)}
    </motion.section>
  );
}
