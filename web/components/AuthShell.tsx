"use client";
import { motion } from "framer-motion";
import { Logo } from "./Logo";

export function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden px-4 py-10">
      <motion.div aria-hidden className="pointer-events-none absolute -left-40 -top-40 h-[28rem] w-[28rem] rounded-full bg-lime/30 blur-3xl"
        animate={{ scale: [1, 1.12, 1], opacity: [0.5, 0.8, 0.5] }} transition={{ duration: 9, repeat: Infinity }} />
      <motion.img src="/emblem-black.png" alt="" aria-hidden className="logo-light pointer-events-none absolute -bottom-24 -right-24 w-[26rem] opacity-[0.05]"
        animate={{ rotate: [0, 8, 0] }} transition={{ duration: 24, repeat: Infinity }} />
      <motion.section initial={{ opacity: 0, y: 30, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }} className="card relative w-full max-w-[440px] p-7 sm:p-9">
        <div className="flex justify-center"><Logo height={38} /></div>
        <h1 className="mt-7 text-center text-2xl font-extrabold">{title}</h1>
        <p className="mt-1 text-center text-sm text-body">{subtitle}</p>
        <div className="mt-7">{children}</div>
      </motion.section>
      <p className="absolute bottom-4 text-center text-xs text-muted">Private platform · access by invitation only</p>
    </main>
  );
}

export const field = "mt-2 w-full rounded-2xl border border-line bg-soft px-4 py-3 text-[15px] font-semibold outline-none transition focus:border-ink";
export const label = "text-xs font-bold uppercase tracking-wider text-muted";
