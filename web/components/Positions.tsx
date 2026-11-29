"use client";
import { AnimatePresence, motion } from "framer-motion";
import { NAME } from "@/lib/config";
import { ago, price, usd } from "@/lib/format";
import type { Order, Position } from "@/lib/types";
import { AnimatedNumber } from "./AnimatedNumber";
import { HoldGuide, OrderExpiry } from "./HoldGuide";

export function Positions({ positions, orders }: { positions: Position[]; orders: Order[] }) {
  const total = positions.reduce((s, p) => s + p.pnl, 0);
  return (
    <section id="positions" className="card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-4">
        <div>
          <h2 className="text-[17px] font-extrabold">Open positions</h2>
          <p className="text-xs text-muted">Sized for your equity · P&L marks to live Binance prices</p>
        </div>
        <div className="sm:text-right">
          <div className="text-[11px] font-bold uppercase tracking-wider text-muted">Open P&L</div>
          <AnimatedNumber value={total} format={(v) => `${v >= 0 ? "+" : ""}${usd(v)} USDT`} className={`text-lg font-extrabold ${total >= 0 ? "text-gain" : "text-loss"}`} flash={false} />
        </div>
      </div>
      <div className="divide-y divide-line sm:hidden">
        {positions.map((p, i) => (
          <motion.div key={p.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }} className="px-5 py-3.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="font-extrabold">{NAME[p.asset]}</span>
                <span className={`pill px-2 py-0.5 text-[11px] font-extrabold ${p.side === "LONG" ? "bg-gain-soft text-gain" : "bg-loss-soft text-loss"}`}>{p.side}</span>
                <span className="text-xs text-muted">{p.sleeve}-bar</span>
              </div>
              <span className={`num font-extrabold ${p.r >= 0 ? "text-gain" : "text-loss"}`}>{p.r >= 0 ? "+" : ""}{p.r.toFixed(2)}R</span>
            </div>
            <div className="num mt-1.5 grid grid-cols-3 gap-2 text-xs text-body">
              <div><div className="text-muted">Entry</div>{price(p.entry, p.asset)}</div>
              <div><div className="text-muted">Stop</div><span className="text-loss">{price(p.stop, p.asset)}</span></div>
              <div className="text-right"><div className="text-muted">P&L</div><span className={p.pnl >= 0 ? "text-gain" : "text-loss"}>{p.pnl >= 0 ? "+" : ""}{usd(p.pnl)}</span></div>
            </div>
            <div className="mt-2.5"><HoldGuide p={p} /></div>
          </motion.div>
        ))}
      </div>
      <div className="scroll-thin hidden overflow-x-auto sm:block">
        <table className="w-full min-w-[720px] text-sm">
          <thead>
            <tr className="text-left text-[11px] font-bold uppercase tracking-wider text-muted">
              {["Market", "Side", "Entry", "Live", "Stop", "Size", "P&L", "R"].map((h) => <th key={h} className="px-5 py-3">{h}</th>)}
            </tr>
          </thead>
          <tbody>
            <AnimatePresence initial={false}>
              {positions.flatMap((p, i) => [(
                <motion.tr key={p.label} layout initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
                  transition={{ delay: i * 0.03 }} className="border-t border-line">
                  <td className="px-5 py-3"><div className="font-extrabold">{NAME[p.asset]}</div><div className="text-xs text-muted">{p.sleeve}-bar · {ago(p.opened)}</div></td>
                  <td className="px-5 py-3"><span className={`pill px-2.5 py-1 text-xs font-extrabold ${p.side === "LONG" ? "bg-gain-soft text-gain" : "bg-loss-soft text-loss"}`}>{p.side}</span></td>
                  <td className="num px-5 py-3">{price(p.entry, p.asset)}</td>
                  <td className="px-5 py-3"><AnimatedNumber value={p.mark} format={(v) => price(v, p.asset)} className="font-bold" /></td>
                  <td className="num px-5 py-3 text-loss">{price(p.stop, p.asset)}</td>
                  <td className="num px-5 py-3">{p.qty.toFixed(4)}</td>
                  <td className={`num px-5 py-3 font-bold ${p.pnl >= 0 ? "text-gain" : "text-loss"}`}>{p.pnl >= 0 ? "+" : ""}{usd(p.pnl)}</td>
                  <td className={`num px-5 py-3 font-extrabold ${p.r >= 0 ? "text-gain" : "text-loss"}`}>{p.r >= 0 ? "+" : ""}{p.r.toFixed(2)}R</td>
                </motion.tr>), (
                <motion.tr key={p.label + "-g"} initial={{ opacity: 0 }} animate={{ opacity: 1 }}><td colSpan={8} className="px-5 pb-3"><HoldGuide p={p} /></td></motion.tr>
              )])}
            </AnimatePresence>
          </tbody>
        </table>
        {!positions.length && <p className="px-5 py-8 text-center text-sm text-muted">No open positions.</p>}
      </div>
      {orders.length > 0 && (
        <div className="border-t border-line bg-soft/60 px-5 py-4">
          <h3 className="text-sm font-extrabold">Pending limit orders for the next 4h bar</h3>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {orders.map((o) => (
              <motion.div key={o.label} initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} className="rounded-2xl bg-card p-3 text-sm">
                <span className={`font-extrabold ${o.side === "LONG" ? "text-gain" : "text-loss"}`}>{o.side}</span> {NAME[o.asset]} · limit <b className="num">{price(o.price, o.asset)}</b> · stop <span className="num text-loss">{price(o.stop, o.asset)}</span> · size <span className="num">{o.qty.toFixed(4)}</span> · risk <span className="num">{usd(o.risk_usdt)}</span>
                <div className="mt-1"><OrderExpiry expires={o.expires} /></div>
              </motion.div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
