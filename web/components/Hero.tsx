"use client";
import { motion, type Variants } from "framer-motion";

const DRAW = { hidden: { pathLength: 0 }, show: { pathLength: 1 } } as unknown as Variants;
import { useEffect, useState } from "react";
import { BAR_SECONDS } from "@/lib/config";
import { pct, usd } from "@/lib/format";
import type { Overview, Performance } from "@/lib/types";

function useCountdown() {
  const [now, setNow] = useState(0);                       // 0 until mounted: no server/client time mismatch
  useEffect(() => { setNow(Date.now()); const t = setInterval(() => setNow(Date.now()), 250); return () => clearInterval(t); }, []);
  if (!now) return { left: 0, frac: 0, ready: false };
  const s = now / 1000;
  const next = Math.ceil(s / BAR_SECONDS) * BAR_SECONDS;
  return { left: next - s, frac: 1 - (next - s) / BAR_SECONDS, ready: true };
}

export function Hero({ overview, perf }: { overview: Overview | null; perf: Performance | null }) {
  const { left, frac, ready } = useCountdown();
  const h = Math.floor(left / 3600), m = Math.floor((left % 3600) / 60), s = Math.floor(left % 60);
  const R = 46, C = 2 * Math.PI * R;
  const words = ["Trend-following", "signals,", "live."];
  return (
    <section className="relative overflow-hidden rounded-[28px] bg-[#121319] px-6 py-8 text-white sm:px-10 sm:py-10">
      <motion.div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-lime/20 blur-3xl"
        animate={{ scale: [1, 1.15, 1], opacity: [0.5, 0.8, 0.5] }} transition={{ duration: 8, repeat: Infinity }} />
      <motion.img src="/emblem-white.png" alt="" aria-hidden className="pointer-events-none absolute -bottom-16 right-[38%] hidden w-64 opacity-[0.06] lg:block"
        initial={{ rotate: -8, opacity: 0 }} animate={{ rotate: 0, opacity: 0.06 }} transition={{ duration: 1.4 }} />
      <svg className="pointer-events-none absolute bottom-0 left-0 h-24 w-full opacity-30" viewBox="0 0 800 120" preserveAspectRatio="none" aria-hidden>
        <motion.path d="M0,100 C120,90 160,40 260,60 C360,80 380,20 480,30 C580,40 620,90 700,50 L800,20" fill="none" stroke="#C8EE55" strokeWidth="3"
          variants={DRAW} initial="hidden" animate="show" transition={{ duration: 2.2, ease: "easeInOut" }} />
      </svg>
      <div className="relative grid items-center gap-8 lg:grid-cols-[1.4fr_1fr]">
        <div>
          <motion.span initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="pill inline-flex items-center gap-2 bg-lime/15 px-3 py-1 text-xs font-bold text-lime">
            <span className="h-1.5 w-1.5 rounded-full bg-lime" /> BTC · ETH · Gold · Silver futures · 4h engine
          </motion.span>
          <h1 className="mt-4 text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-5xl">
            {words.map((w, i) => (
              <motion.span key={w} className={`mr-3 inline-block ${i === 2 ? "text-lime" : ""}`} initial={{ opacity: 0, y: 24, filter: "blur(6px)" }}
                animate={{ opacity: 1, y: 0, filter: "blur(0px)" }} transition={{ delay: 0.15 + i * 0.12, duration: 0.6, ease: [0.22, 1, 0.36, 1] }}>{w}</motion.span>
            ))}
          </h1>
          <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.6 }} className="mt-3 max-w-xl text-[15px] text-white/70">
            A breakout ensemble with ratchet stops and volatility-aware sizing. Every step the machine takes is shown live, to the millisecond.
          </motion.p>
          <div className="mt-6 grid max-w-xl grid-cols-3 gap-2 sm:gap-3">
            {[["Paper equity", perf ? `${usd(perf.equity_now).split(".")[0]}` : "—"], ["Return", perf ? pct(perf.return_pct) : "—"], ["Data", overview?.source?.replace("binance-", "") ?? "—"]].map(([k, v], i) => (
              <motion.div key={k} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.7 + i * 0.08 }} className="min-w-0 rounded-2xl bg-white/5 px-3 py-3 ring-1 ring-white/10 sm:px-4">
                <div className="text-[11px] font-bold uppercase tracking-wider text-white/50">{k}</div>
                <div className="num mt-0.5 truncate text-[15px] font-extrabold sm:text-lg">{v}</div>
              </motion.div>
            ))}
          </div>
        </div>
        <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.3, type: "spring", stiffness: 120 }}
          className="mx-auto flex items-center gap-5 rounded-3xl bg-white/5 p-5 ring-1 ring-white/10">
          <svg width="120" height="120" viewBox="0 0 120 120" aria-hidden>
            <circle cx="60" cy="60" r={R} stroke="rgba(255,255,255,.1)" strokeWidth="10" fill="none" />
            <circle cx="60" cy="60" r={R} stroke="#C8EE55" strokeWidth="10" fill="none" strokeLinecap="round"
              strokeDasharray={C} strokeDashoffset={C * (1 - frac)} transform="rotate(-90 60 60)" style={{ transition: "stroke-dashoffset .25s linear" }} />
            <text x="60" y="66" textAnchor="middle" className="num" fill="white" fontSize="18" fontWeight="800">{ready ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : "–:––:––"}</text>
          </svg>
          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-white/50">Next 4h close</div>
            <div className="mt-1 text-sm text-white/80">Engine scans all markets<br />20 s after the bar closes</div>
            <div className="mt-2 text-xs font-semibold text-lime">{overview?.positions ?? 0} open · {overview?.orders ?? 0} pending</div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
