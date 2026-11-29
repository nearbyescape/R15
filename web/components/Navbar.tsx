"use client";
import { motion } from "framer-motion";
import { Bell, BellRing, LogOut, Settings2, ShieldCheck } from "lucide-react";
import { send } from "@/lib/api";
import type { Me } from "@/lib/types";
import { Logo } from "./Logo";

export function Navbar({ feed, latency, engineUp, alerts, onAlerts, onSettings, me }: {
  feed: string; latency: number; engineUp: boolean; alerts: boolean; onAlerts: () => void; onSettings: () => void; me: Me | null;
}) {
  const logout = async () => { await send("/api/auth/logout", "POST").catch(() => undefined); window.location.replace("/login/"); };
  return (
    <motion.header initial={{ y: -40, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className="sticky top-3 z-40 mx-auto mt-3 flex w-[calc(100%-24px)] max-w-[1400px] items-center justify-between gap-3 rounded-full border border-line bg-card/85 px-4 py-2.5 shadow-card backdrop-blur-xl sm:px-5">
      <a href="/" aria-label="KorouX home"><Logo height={26} /></a>
      <nav className="hidden items-center gap-6 text-[15px] font-medium text-body xl:flex">
        {["Markets", "Chart", "Signals", "Positions", "Learn"].map((n) => (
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
        {me?.role === "super_admin" && (
          <a href="/admin/" aria-label="Admin" title="Admin" className="grid h-10 w-10 place-items-center rounded-full bg-soft transition hover:scale-105"><ShieldCheck size={18} /></a>
        )}
        <button onClick={logout} aria-label="Sign out" title={me ? `Sign out ${me.username}` : "Sign out"} className="grid h-10 w-10 place-items-center rounded-full bg-soft transition hover:scale-105 active:scale-95">
          <LogOut size={17} />
        </button>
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
