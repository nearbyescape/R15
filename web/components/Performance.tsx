"use client";
import { motion } from "framer-motion";
import { AreaSeriesPartialOptions, createChart, UTCTimestamp } from "lightweight-charts";
import { useEffect, useRef } from "react";
import { NAME } from "@/lib/config";
import { pct, price } from "@/lib/format";
import type { Performance as Perf } from "@/lib/types";

const css = (v: string) => `rgb(${getComputedStyle(document.documentElement).getPropertyValue(v).trim().split(" ").join(",")})`;

export function Performance({ perf }: { perf: Perf | null }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!box.current || !perf?.equity?.length) return;
    const c = createChart(box.current, {
      autoSize: true, layout: { background: { color: "transparent" }, textColor: css("--muted"), fontFamily: "Manrope Variable, sans-serif" },
      grid: { vertLines: { visible: false }, horzLines: { color: css("--line") } },
      rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false }, handleScroll: false, handleScale: false,
    });
    const opts: AreaSeriesPartialOptions = { lineColor: "#121319", topColor: "rgba(200,238,85,.55)", bottomColor: "rgba(200,238,85,0)", lineWidth: 2 };
    if (document.documentElement.dataset.theme === "dark" || matchMedia("(prefers-color-scheme: dark)").matches) opts.lineColor = "#c8ee55";
    c.addAreaSeries(opts).setData(perf.equity.map((p) => ({ time: p.time as UTCTimestamp, value: p.value })));
    c.timeScale().fitContent();
    return () => c.remove();
  }, [perf]);
  const stats = perf ? [
    ["Return", pct(perf.return_pct)], ["Max drawdown", pct(perf.max_dd_pct)], ["Sharpe", perf.sharpe.toFixed(2)],
    ["Trades", String(perf.trades)], ["Win rate", `${perf.win_rate_pct.toFixed(0)}%`], ["Profit factor", perf.profit_factor.toFixed(2)],
  ] : [];
  return (
    <section id="performance" className="card overflow-hidden">
      <div className="border-b border-line px-5 py-4">
        <h2 className="text-[17px] font-extrabold">Paper-trading performance</h2>
        <p className="text-xs text-muted">The system run forward on live data since {perf ? new Date(perf.start * 1000).toLocaleDateString() : "—"} · all fees and funding included</p>
      </div>
      <div className="grid grid-cols-3 gap-px bg-line sm:grid-cols-6">
        {stats.map(([k, v], i) => (
          <motion.div key={k} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 + i * 0.05 }} className="bg-card px-4 py-3">
            <div className="text-[11px] font-bold uppercase tracking-wider text-muted">{k}</div>
            <div className="num text-lg font-extrabold">{v}</div>
          </motion.div>
        ))}
      </div>
      <div ref={box} className="h-[240px] w-full px-2 pt-2" />
      {perf && (
        <div className="scroll-thin max-h-[260px] overflow-y-auto border-t border-line">
          <table className="w-full text-sm">
            <tbody>
              {perf.recent_trades.slice(0, 15).map((t, i) => (
                <tr key={i} className="border-b border-line last:border-0">
                  <td className="px-5 py-2.5 font-bold">{NAME[t.asset]} <span className="text-xs font-semibold text-muted">{t.label.split(":")[1]}-bar</span></td>
                  <td className={`px-3 py-2.5 text-xs font-extrabold ${t.side > 0 ? "text-gain" : "text-loss"}`}>{t.side > 0 ? "LONG" : "SHORT"}</td>
                  <td className="num px-3 py-2.5 text-body">{price(t.entry, t.asset)} → {price(t.exit, t.asset)}</td>
                  <td className="px-3 py-2.5 text-xs text-muted">{new Date(t.exit_time * 1000).toLocaleDateString()}</td>
                  <td className={`num px-5 py-2.5 text-right font-extrabold ${t.r >= 0 ? "text-gain" : "text-loss"}`}>{t.r >= 0 ? "+" : ""}{t.r.toFixed(2)}R</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
