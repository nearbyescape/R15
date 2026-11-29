"use client";
import { motion } from "framer-motion";
import { TrendingDown, TrendingUp } from "lucide-react";
import { pct, price } from "@/lib/format";
import type { Market, Tick } from "@/lib/types";
import { AnimatedNumber } from "./AnimatedNumber";
import { Sparkline } from "./Sparkline";

export function Markets({ markets, ticks }: { markets: Market[]; ticks: Record<string, Tick> }) {
  return (
    <section id="markets" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {(markets.length ? markets : Array.from({ length: 4 }, () => null)).map((m, i) => (
        <motion.div key={m?.asset ?? i} initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 + i * 0.07, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
          whileHover={{ y: -4, transition: { duration: 0.2 } }} className="card p-5">
          {m ? (() => {
            const live = ticks[m.asset]?.price ?? m.price;
            const ch = m.change_24h_pct + (100 * (live - m.price)) / m.price;
            const up = m.trend === "up";
            return (
              <>
                <div className="flex items-start justify-between">
                  <div>
                    <div className="text-sm font-bold text-muted">{m.symbol} · perp</div>
                    <div className="text-xl font-extrabold">{m.name}</div>
                  </div>
                  <span className={`pill flex items-center gap-1 px-2.5 py-1 text-[11px] font-extrabold ${up ? "bg-gain-soft text-gain" : "bg-loss-soft text-loss"}`}>
                    {up ? <TrendingUp size={13} /> : <TrendingDown size={13} />}{up ? "Uptrend" : "Downtrend"}
                  </span>
                </div>
                <div className="mt-4 flex items-end justify-between">
                  <div>
                    <AnimatedNumber value={live} format={(v) => `$${price(v, m.asset)}`} className="text-[26px] font-extrabold leading-none" />
                    <div className={`num mt-1.5 text-sm font-bold ${ch >= 0 ? "text-gain" : "text-loss"}`}>{pct(ch)} <span className="font-semibold text-muted">24h</span></div>
                  </div>
                  <Sparkline data={[...m.spark.slice(0, -1), live]} up={ch >= 0} />
                </div>
                <div className="mt-3 text-xs font-semibold text-muted">{m.open_sleeves ? `${m.open_sleeves} of 5 sleeves in a trade` : "No open sleeves · watching for breakouts"}</div>
              </>
            );
          })() : <div className="h-[132px] rounded-2xl skeleton" />}
        </motion.div>
      ))}
    </section>
  );
}
