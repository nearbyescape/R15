"use client";
import { motion } from "framer-motion";
import { FlaskConical } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { get, send } from "@/lib/api";
import { NAME } from "@/lib/config";

interface Stats { profit_usdt: number; return_pct: number; max_dd_pct: number; trades: number; win_rate_pct: number;
  profit_factor: number | null; avg_r: number; curve: { time: number; value: number }[] }
interface Lab { mode: "shadow" | "live" | "off"; available: boolean; error?: string; waiting?: boolean; since?: number;
  model?: { trained_through: string; trades: number; win_rate: number }; current?: Stats; model_sized?: Stats;
  recent_scores?: { time: number; asset: string; sleeve: number; side: string; mult: number; rating: string; outcome_r: number | null }[] }

const pct = (v: number) => `${v >= 0 ? "+" : ""}${v.toFixed(2)}%`;

function Curves({ a, b }: { a: Stats["curve"]; b: Stats["curve"] }) {
  const W = 560, H = 120;
  const all = [...a, ...b];
  if (a.length < 2 || b.length < 2) return <div className="grid h-[120px] place-items-center rounded-2xl bg-soft text-xs text-muted">The curves appear after the first few days.</div>;
  const t0 = Math.min(...all.map((p) => p.time)), t1 = Math.max(...all.map((p) => p.time)) || t0 + 1;
  const lo = Math.min(...all.map((p) => p.value)), hi = Math.max(...all.map((p) => p.value)), span = hi - lo || 1;
  const path = (c: Stats["curve"]) => c.map((p, i) => `${i ? "L" : "M"}${(((p.time - t0) / (t1 - t0 || 1)) * W).toFixed(1)},${(6 + (1 - (p.value - lo) / span) * (H - 12)).toFixed(1)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="h-[120px] w-full rounded-2xl bg-soft">
      <path d={path(a)} fill="none" stroke="rgb(var(--muted))" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      <path d={path(b)} fill="none" stroke="rgb(var(--lime-deep))" strokeWidth="2.5" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

/** Model sizing, side by side with the current sizing, and the switch to make it live (super admin). */
export function LabCard() {
  const [lab, setLab] = useState<Lab | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const load = useCallback(() => get<Lab>("/api/admin/lab").then(setLab).catch(() => undefined), []);
  useEffect(() => { load(); const t = setInterval(load, 60_000); return () => clearInterval(t); }, [load]);
  const setMode = async (mode: "shadow" | "live") => {
    if (mode === "live" && !window.confirm("Use model sizing for live signals?\n\nEvery new order's size will include the model's rating (0.5x to 1.5x). The same trades, sized differently. You can switch back to Shadow at any time.")) return;
    setBusy(true); setMsg("");
    try { await send("/api/settings", "PUT", { sizing: mode }); setMsg(mode === "live" ? "Model sizing is live. Sizes update at the next cycle." : "Back to shadow: live sizing unchanged."); setTimeout(load, 4000); }
    catch (e) { setMsg((e as Error).message); }
    setBusy(false);
  };
  if (!lab) return null;
  const days = lab.since ? Math.max(0, Math.floor((Date.now() / 1000 - lab.since) / 86400)) : 0;
  const rows: [string, (s: Stats) => string][] = [
    ["Profit on your capital", (s) => `${s.profit_usdt >= 0 ? "+" : ""}${s.profit_usdt.toLocaleString("en-US", { maximumFractionDigits: 2 })} USDT`],
    ["Return", (s) => pct(s.return_pct)], ["Worst fall", (s) => `${s.max_dd_pct.toFixed(2)}%`],
    ["Closed trades", (s) => String(s.trades)], ["Win rate", (s) => `${s.win_rate_pct.toFixed(0)}%`],
    ["Profit factor", (s) => (s.profit_factor == null ? "—" : s.profit_factor.toFixed(2))], ["Avg per trade", (s) => `${s.avg_r >= 0 ? "+" : ""}${s.avg_r.toFixed(2)}R`]];
  return (
    <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.11 }} className="card p-6">
      <div className="flex flex-wrap items-center gap-2">
        <FlaskConical size={18} className="text-lime-deep" />
        <h2 className="text-xl font-extrabold">Lab · Model sizing</h2>
        <span className={`pill px-2.5 py-1 text-[11px] font-extrabold ${lab.mode === "live" ? "bg-lime text-[#121319]" : "bg-soft text-body"}`}>
          {lab.mode === "live" ? "LIVE" : lab.mode === "shadow" ? "SHADOW" : "OFF"}</span>
      </div>
      <p className="mt-1 text-sm text-body">
        Same trades, sized by a model trained on {lab.model ? `${lab.model.trades.toLocaleString()} past trades (to ${lab.model.trained_through.slice(0, 10)})` : "past trades"}:
        strong breakouts up to 1.5x, weak ones down to 0.5x. In tests it earned about a third more at the same drawdown (Jan 2024-May 2026).
        {lab.mode === "shadow" && " In shadow mode it runs beside your live account and changes nothing you trade."}
      </p>
      {!lab.available ? (
        <p className="mt-4 rounded-2xl bg-loss-soft p-4 text-sm font-semibold text-loss">Model sizing is unavailable on this server: {lab.error || "no model file"}.</p>
      ) : lab.waiting || !lab.current || !lab.model_sized ? (
        <p className="mt-4 rounded-2xl bg-soft p-4 text-sm text-muted">Waiting for the engine's first cycle…</p>
      ) : (
        <>
          <div className="mt-4 overflow-hidden rounded-2xl border border-line">
            <table className="w-full text-sm">
              <thead><tr className="bg-soft text-left text-[11px] font-bold uppercase tracking-wider text-muted">
                <th className="px-4 py-2" title="Counted only after the model's training data ends, so every result is out of sample">
                  Since {lab.since ? new Date(lab.since * 1000).toLocaleDateString() : "—"} ({days} days)</th>
                <th className="px-4 py-2">Current sizing</th><th className="px-4 py-2 text-lime-deep">Model sizing</th></tr></thead>
              <tbody>{rows.map(([k, f]) => (
                <tr key={k} className="border-t border-line"><td className="px-4 py-2 text-body">{k}</td>
                  <td className="num px-4 py-2 font-bold">{f(lab.current!)}</td><td className="num px-4 py-2 font-extrabold">{f(lab.model_sized!)}</td></tr>
              ))}</tbody>
            </table>
          </div>
          <div className="mt-3"><Curves a={lab.current.curve} b={lab.model_sized.curve} /></div>
          <div className="mt-1 flex gap-4 text-[11px] font-semibold text-muted">
            <span className="flex items-center gap-1"><i className="inline-block h-0.5 w-4 bg-muted" />current</span>
            <span className="flex items-center gap-1"><i className="inline-block h-0.5 w-4 bg-lime-deep" />model sizing</span>
            <span>both start at 100 · counted only after the model's training data</span>
            <span className="ml-auto">{lab.current.trades + lab.model_sized.trades < 80 ? "Judge after 6-8 weeks and about 40 closed trades." : "Enough trades to compare."}</span>
          </div>
          {!!lab.recent_scores?.length && (
            <div className="mt-4">
              <div className="text-[11px] font-bold uppercase tracking-wider text-muted">Latest model ratings</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {lab.recent_scores.slice(0, 12).map((r, i) => (
                  <span key={i} className={`pill px-2.5 py-1 text-[11px] font-bold ${r.rating === "strong" ? "bg-gain-soft text-gain" : r.rating === "weak" ? "bg-loss-soft text-loss" : "bg-soft text-body"}`}
                    title={new Date(r.time * 1000).toLocaleString()}>
                    {NAME[r.asset] ?? r.asset} {r.side[0]}{r.sleeve} · {r.mult.toFixed(2)}x{r.outcome_r != null ? ` · ${r.outcome_r >= 0 ? "+" : ""}${r.outcome_r.toFixed(1)}R` : ""}
                  </span>
                ))}
              </div>
            </div>
          )}
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="text-sm font-bold">Signals use:</span>
            {(["shadow", "live"] as const).map((m) => (
              <button key={m} disabled={busy || lab.mode === m} onClick={() => setMode(m)}
                className={`pill px-4 py-2 text-sm font-extrabold transition disabled:cursor-default ${lab.mode === m ? (m === "live" ? "bg-lime text-[#121319]" : "bg-[#121319] text-white") : "bg-soft text-body hover:bg-line"}`}>
                {m === "shadow" ? "Current sizing (model in shadow)" : "Model sizing"}</button>
            ))}
          </div>
          {msg && <p className="mt-2 text-sm font-semibold text-body">{msg}</p>}
        </>
      )}
    </motion.section>
  );
}
