"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, CircleCheck, MoveVertical, Send, XCircle } from "lucide-react";
import { send } from "@/lib/api";
import { clockMs } from "@/lib/format";
import type { SignalEvent } from "@/lib/types";

const META: Record<string, { label: string; cls: string; icon: React.ReactNode }> = {
  ORDER: { label: "New order", cls: "bg-lime text-[#121319]", icon: <Send size={14} /> },
  FILLED: { label: "Filled", cls: "bg-gain-soft text-gain", icon: <CircleCheck size={14} /> },
  STOP_MOVE: { label: "Move stop", cls: "bg-soft text-ink", icon: <MoveVertical size={14} /> },
  CLOSED: { label: "Closed", cls: "bg-[#121319] text-white", icon: <XCircle size={14} /> },
  TEST: { label: "Test", cls: "bg-soft text-body", icon: <Send size={14} /> },
};

export function SignalFeed({ signals }: { signals: SignalEvent[] }) {
  return (
    <section id="signals" className="card flex flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-5 py-4">
        <div>
          <h2 className="text-[17px] font-extrabold">Signals</h2>
          <p className="text-xs text-muted">Orders to place, stops to move, positions closed</p>
        </div>
        <button onClick={() => send("/api/push/test", "POST").catch(() => undefined)}
          className="pill bg-soft px-3 py-1.5 text-xs font-bold text-body transition hover:bg-line">Send test alert</button>
      </div>
      <div className="scroll-thin max-h-[520px] space-y-2 overflow-y-auto p-3">
        <AnimatePresence initial={false}>
          {signals.map((s, i) => {
            const m = META[s.type] ?? META.TEST;
            const long = (s.side ?? "").startsWith("L");
            return (
              <motion.article key={`${s.id ?? s.ts}-${s.label}-${i}`} layout initial={{ opacity: 0, x: 40, scale: 0.96 }}
                animate={{ opacity: 1, x: 0, scale: 1 }} exit={{ opacity: 0, x: -20 }}
                transition={{ type: "spring", stiffness: 380, damping: 30, delay: Math.min(i, 6) * 0.03 }}
                whileHover={{ y: -2 }} className="rounded-2xl border border-line p-3.5 transition-shadow hover:shadow-card">
                <div className="flex items-center gap-2">
                  <span className={`pill flex items-center gap-1 px-2.5 py-1 text-[11px] font-extrabold ${m.cls}`}>{m.icon}{m.label}</span>
                  {s.side && <span className={`flex items-center text-xs font-extrabold ${long ? "text-gain" : "text-loss"}`}>
                    {long ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}{s.side}</span>}
                  <span className="num ml-auto text-[11px] font-semibold text-muted">{clockMs(s.ts)}</span>
                </div>
                <h3 className="mt-2 text-[15px] font-extrabold leading-snug">{s.title}</h3>
                <p className="num mt-0.5 text-[13px] text-body">{s.body}</p>
              </motion.article>
            );
          })}
        </AnimatePresence>
        {!signals.length && (
          <div className="grid place-items-center rounded-2xl bg-soft px-6 py-10 text-center">
            <p className="text-sm font-bold">No signals yet</p>
            <p className="mt-1 text-xs text-muted">New orders appear here within seconds of each 4h close.</p>
          </div>
        )}
      </div>
    </section>
  );
}
