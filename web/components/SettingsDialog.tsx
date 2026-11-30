"use client";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { useEffect, useState } from "react";
import { send } from "@/lib/api";

const LEVELS = [["standard", "Standard", "1% risk per trade"], ["growth", "Growth", "1.5% risk"], ["aggressive", "Aggressive", "2% risk"]];

export function SettingsDialog({ open, onClose, settings, onSaved, isAdmin }: {
  open: boolean; onClose: () => void; settings?: { equity: number; risk_level: string }; onSaved: () => void; isAdmin: boolean;
}) {
  const [equity, setEquity] = useState(String(settings?.equity ?? 10000));
  const [level, setLevel] = useState(settings?.risk_level ?? "standard");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!settings) return;
    if (Number.isFinite(settings.equity)) setEquity(String(settings.equity));
    if (settings.risk_level) setLevel(settings.risk_level);
  }, [settings]);
  const save = async () => {
    setBusy(true);
    try { await send("/api/settings", "PUT", isAdmin ? { equity: Number(equity), risk_level: level } : { equity: Number(equity) }); onSaved(); onClose(); }
    finally { setBusy(false); }
  };
  return (
    <AnimatePresence>
      {open && (
        <motion.div className="fixed inset-0 z-50 grid place-items-end bg-black/40 backdrop-blur-sm sm:place-items-center" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
          <motion.div role="dialog" aria-label="Settings" onClick={(e) => e.stopPropagation()} initial={{ y: 60, opacity: 0, scale: 0.97 }} animate={{ y: 0, opacity: 1, scale: 1 }}
            exit={{ y: 40, opacity: 0 }} transition={{ type: "spring", stiffness: 300, damping: 28 }} className="w-full max-w-md rounded-t-[28px] bg-card p-6 sm:rounded-[28px]">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-extrabold">Settings</h2>
              <button onClick={onClose} aria-label="Close" className="grid h-9 w-9 place-items-center rounded-full bg-soft"><X size={16} /></button>
            </div>
            <label className="mt-5 block text-xs font-bold uppercase tracking-wider text-muted">Trading capital (USDT)</label>
            <input value={equity} onChange={(e) => setEquity(e.target.value.replace(/[^0-9.]/g, ""))} inputMode="decimal"
              className="num mt-2 w-full rounded-2xl border border-line bg-soft px-4 py-3 text-lg font-extrabold outline-none focus:border-ink" />
            <p className="mt-1 text-xs text-muted">Order sizes in every signal are scaled to this amount.</p>
            {isAdmin ? <>
            <div className="mt-5 text-xs font-bold uppercase tracking-wider text-muted">Risk level (whole platform)</div>
            <div className="mt-2 grid grid-cols-3 gap-2">
              {LEVELS.map(([k, t, d]) => (
                <button key={k} onClick={() => setLevel(k)} className={`rounded-2xl border p-3 text-left transition ${level === k ? "border-transparent bg-[#121319] text-white" : "border-line hover:border-body"}`}>
                  <div className="text-sm font-extrabold">{t}</div><div className={`text-[11px] ${level === k ? "text-lime" : "text-muted"}`}>{d}</div>
                </button>
              ))}
            </div>
            </> : <p className="mt-5 rounded-2xl bg-soft p-3 text-xs text-body">Risk level: <b className="capitalize">{level}</b> · set by the super admin.</p>}
            <button onClick={save} disabled={busy} className="pill mt-6 w-full bg-[#121319] py-3.5 text-sm font-extrabold text-white transition hover:bg-black disabled:opacity-60">
              {busy ? "Saving…" : "Save and recalculate"}
            </button>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
