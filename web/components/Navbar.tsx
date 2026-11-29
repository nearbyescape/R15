"use client";
import { motion } from "framer-motion";
import { Bell, BellRing, Settings2 } from "lucide-react";
import { PRODUCT } from "@/lib/config";

export function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <motion.div initial={{ rotate: -20, scale: 0.6, opacity: 0 }} animate={{ rotate: 0, scale: 1, opacity: 1 }}
        transition={{ type: "spring", stiffness: 260, damping: 16 }}
        className="relative grid h-9 w-9 place-items-center rounded-xl bg-[#121319]">
        <svg viewBox="0 0 64 64" className="h-6 w-6"><path d="M10 44 L26 28 L34 36 L54 16" fill="none" stroke="#C8EE55" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" /></svg>
        <span className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-lime" />
        <span className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-lime animate-ping2" />
      </motion.div>
      <span className="text-[19px] font-extrabold tracking-tight">{PRODUCT}</span>
    </div>
  );
}

export function Navbar({ feed, latency, engineUp, alerts, onAlerts, onSettings }: {
  feed: string; latency: number; engineUp: boolean; alerts: boolean; onAlerts: () => void; onSettings: () => void;
}) {
  return (
    <motion.header initial={{ y: -40, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className="sticky top-3 z-40 mx-auto mt-3 flex w-[calc(100%-24px)] max-w-[1400px] items-center justify-between gap-3 rounded-full border border-line bg-card/85 px-4 py-2.5 shadow-card backdrop-blur-xl sm:px-5">
      <Logo />
      <nav className="hidden items-center gap-6 text-[15px] font-medium text-body lg:flex">
        {["Markets", "Chart", "Signals", "Positions", "Performance"].map((n) => (
          <a key={n} href={`#${n.toLowerCase()}`} className="transition-colors hover:text-ink">{n}</a>
        ))}
      </nav>
      <div className="flex items-center gap-2">
        <div className="hidden items-center gap-2 rounded-full bg-soft px-3 py-1.5 text-xs font-semibold sm:flex" title="Binance futures feed / engine">
          <span className="relative flex h-2 w-2">
            <span className={`absolute h-2 w-2 rounded-full ${feed === "live" ? "bg-gain animate-ping2" : ""}`} />
            <span className={`h-2 w-2 rounded-full ${feed === "live" ? "bg-gain" : feed === "connecting" ? "bg-amber-400" : "bg-loss"}`} />
          </span>
          <span className="num">{feed === "live" ? `LIVE · ${latency} ms` : feed === "connecting" ? "CONNECTING" : "FEED DOWN"}</span>
          <span className="text-muted">|</span>
          <span className={engineUp ? "text-gain" : "text-loss"}>{engineUp ? "ENGINE ON" : "ENGINE OFF"}</span>
        </div>
        <button onClick={onSettings} aria-label="Settings" className="grid h-10 w-10 place-items-center rounded-full bg-soft transition hover:scale-105 active:scale-95">
          <Settings2 size={18} />
        </button>
        <motion.button whileTap={{ scale: 0.95 }} onClick={onAlerts}
          className={`pill flex items-center gap-2 px-4 py-2.5 text-sm font-bold transition ${alerts ? "bg-lime text-[#121319]" : "bg-[#121319] text-white hover:bg-black"}`}>
          {alerts ? <BellRing size={16} /> : <Bell size={16} />}
          <span className="hidden sm:inline">{alerts ? "Alerts on" : "Enable alerts"}</span>
        </motion.button>
      </div>
    </motion.header>
  );
}
