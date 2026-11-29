"use client";
import { AnimatePresence, motion } from "framer-motion";
import { Activity as ActivityIcon, Cpu, Radio } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { clockMs } from "@/lib/format";
import type { Activity } from "@/lib/types";
import { STAGE_KEY } from "./Learn";

const STAGE_COLOR: Record<string, string> = {
  "cycle.start": "bg-[#121319] text-white", "cycle.done": "bg-lime text-[#121319]", "data.fetch": "bg-soft text-body",
  "data.fallback": "bg-amber-100 text-amber-800", "data.iv": "bg-soft text-body", "iv.size": "bg-soft text-body",
  signals: "bg-gain-soft text-gain", portfolio: "bg-soft text-ink", risk: "bg-soft text-ink", orders: "bg-gain-soft text-gain",
  diff: "bg-soft text-ink", notify: "bg-lime/50 text-[#121319]", watch: "bg-soft text-muted", "watch.live": "bg-[#121319]/5 text-info",
};

export function ActivityPanel({ activity, tps, latency }: { activity: Activity[]; tps: number; latency: number }) {
  const [filter, setFilter] = useState<"all" | "engine" | "live">("all");
  const [help, setHelp] = useState(false);
  const list = useRef<HTMLDivElement>(null);
  const items = useMemo(() => activity.filter((a) => filter === "all" || (a.origin ?? "engine") === filter).slice(-120).reverse(), [activity, filter]);
  const last = activity.filter((a) => a.origin !== "live").at(-1);
  useEffect(() => { list.current?.scrollTo({ top: 0, behavior: "smooth" }); }, [items.length]);
  return (
    <section className="card flex h-full flex-col overflow-hidden" aria-label="Machine activity">
      <div className="flex items-center justify-between border-b border-line px-5 py-4">
        <div className="flex items-center gap-2.5">
          <div className="relative grid h-9 w-9 place-items-center rounded-xl bg-[#121319] text-lime">
            <Cpu size={18} />
            <motion.span className="absolute inset-0 rounded-xl border-2 border-lime" animate={{ opacity: [0.6, 0, 0.6], scale: [1, 1.18, 1] }} transition={{ duration: 2, repeat: Infinity }} />
          </div>
          <div>
            <h2 className="text-[17px] font-extrabold leading-tight">Machine activity</h2>
            <p className="text-xs text-muted">{last ? `last engine step ${clockMs(last.ts)}` : "connecting to engine…"}</p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-xs font-semibold">
          <span className="num flex items-center gap-1 text-body"><Radio size={13} className="text-gain" />{tps} trades/s</span>
          <span className="num flex items-center gap-1 text-body"><ActivityIcon size={13} className="text-info" />{latency} ms</span>
        </div>
      </div>
      <div className="flex gap-1.5 px-5 pt-3">
        {(["all", "engine", "live"] as const).map((f) => (
          <button key={f} onClick={() => setFilter(f)} className={`pill px-3 py-1 text-xs font-bold capitalize transition ${filter === f ? "bg-[#121319] text-white" : "bg-soft text-body"}`}>
            {f === "live" ? "live watch" : f}
          </button>
        ))}
        <button onClick={() => setHelp((h) => !h)} className={`pill ml-auto px-3 py-1 text-xs font-bold transition ${help ? "bg-lime text-[#121319]" : "bg-soft text-body"}`}>What does it mean?</button>
      </div>
      <AnimatePresence>
        {help && (
          <motion.dl initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }}
            className="scroll-thin mx-3 mt-2 max-h-56 space-y-1.5 overflow-y-auto rounded-2xl bg-soft p-3 text-[12px]">
            {Object.entries(STAGE_KEY).map(([k, v]) => (
              <div key={k} className="flex gap-2"><dt className={`pill h-fit shrink-0 px-2 py-0.5 font-semibold ${STAGE_COLOR[k] ?? "bg-card text-body"}`}>{k}</dt><dd className="text-body">{v}</dd></div>
            ))}
          </motion.dl>
        )}
      </AnimatePresence>
      <div ref={list} className="scroll-thin mt-2 flex-1 space-y-1.5 overflow-y-auto px-3 pb-3" style={{ maxHeight: 520 }}>
        <AnimatePresence initial={false} mode="popLayout">
          {items.map((a) => (
            <motion.div key={a.id} layout initial={{ opacity: 0, y: -10, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0 }} transition={{ type: "spring", stiffness: 420, damping: 34 }}
              className={`rounded-2xl px-3 py-2 ${a.level === "error" ? "bg-loss-soft" : a.level === "warn" ? "bg-amber-50 dark:bg-amber-950/30" : "hover:bg-soft"}`}>
              <div className="flex items-center gap-2 text-[11px] font-semibold">
                <span className="num text-muted">{clockMs(a.ts)}</span>
                <span className={`pill px-2 py-0.5 ${STAGE_COLOR[a.stage] ?? "bg-soft text-body"}`}>{a.stage}</span>
                {a.asset && <span className="text-body">{a.asset}</span>}
                {a.duration_ms != null && <span className="num ml-auto text-muted">{a.origin === "live" ? "feed " : ""}{a.duration_ms.toFixed(a.duration_ms < 10 ? 2 : 0)} ms</span>}
              </div>
              <p className="mt-0.5 text-[13px] leading-snug text-ink" title={STAGE_KEY[a.stage]}>{a.message}</p>
            </motion.div>
          ))}
        </AnimatePresence>
        {!items.length && <div className="m-3 h-20 rounded-2xl skeleton" />}
      </div>
    </section>
  );
}
