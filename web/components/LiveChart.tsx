"use client";
import { AnimatePresence, motion } from "framer-motion";
import { CandlestickData, createChart, IChartApi, IPriceLine, ISeriesApi, LineStyle, SeriesMarker, Time, UTCTimestamp } from "lightweight-charts";
import { useEffect, useMemo, useRef, useState } from "react";
import { ASSETS, NAME, SYMBOL } from "@/lib/config";
import { price } from "@/lib/format";
import type { Kline } from "@/lib/binance";
import type { ChartData, Tick } from "@/lib/types";
import { AnimatedNumber } from "./AnimatedNumber";
import { ChartKey } from "./Learn";

const css = (v: string) => (typeof window === "undefined" ? "#000" : `rgb(${getComputedStyle(document.documentElement).getPropertyValue(v).trim().split(" ").join(",")})`);
type Layer = "ema" | "ch20" | "ch100" | "trades" | "levels";
const LAYERS: [Layer, string][] = [["ema", "EMA 200"], ["ch20", "20-bar channel"], ["ch100", "100-bar channel"], ["trades", "Entries & exits"], ["levels", "Stops & orders"]];

export function LiveChart({ charts, ticks, kline }: { charts: Record<string, ChartData>; ticks: Record<string, Tick>; kline: Kline | null }) {
  const [asset, setAsset] = useState<string>("BTC");
  const [layers, setLayers] = useState<Record<Layer, boolean>>({ ema: true, ch20: true, ch100: true, trades: true, levels: true });
  const box = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const series = useRef<Record<string, ISeriesApi<any>>>({});
  const lines = useRef<IPriceLine[]>([]);
  const lastBar = useRef<CandlestickData | null>(null);
  const data = charts[asset];

  // create chart once
  useEffect(() => {
    if (!box.current) return;
    const c = createChart(box.current, {
      autoSize: true,
      layout: { background: { color: "transparent" }, textColor: css("--muted"), fontFamily: "Manrope Variable, Manrope, sans-serif" },
      grid: { vertLines: { color: css("--line") }, horzLines: { color: css("--line") } },
      localization: { priceFormatter: (v: number) => v.toLocaleString("en-US", { maximumFractionDigits: v >= 100 ? 0 : v >= 10 ? 2 : 3 }) },
      rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false, timeVisible: true, secondsVisible: false },
      crosshair: { mode: 1 },
    });
    const up = css("--gain"), dn = css("--loss");
    series.current = {
      candles: c.addCandlestickSeries({ upColor: up, downColor: dn, wickUpColor: up, wickDownColor: dn, borderVisible: false }),
      ema: c.addLineSeries({ color: css("--info"), lineWidth: 2, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }),
      u20: c.addLineSeries({ color: "#9fc72a", lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }),
      l20: c.addLineSeries({ color: "#9fc72a", lineWidth: 1, lineStyle: LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }),
      u100: c.addLineSeries({ color: css("--muted"), lineWidth: 1, lineStyle: LineStyle.Dotted, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }),
      l100: c.addLineSeries({ color: css("--muted"), lineWidth: 1, lineStyle: LineStyle.Dotted, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }),
    };
    chart.current = c;
    return () => { c.remove(); chart.current = null; };
  }, []);

  // load data + overlays for the selected asset
  useEffect(() => {
    const s = series.current;
    if (!data || !s.candles) return;
    const t = (x: number) => x as UTCTimestamp;
    s.candles.setData(data.candles.map((c) => ({ ...c, time: t(c.time) })));
    lastBar.current = data.candles.length ? { ...data.candles[data.candles.length - 1], time: t(data.candles[data.candles.length - 1].time) } : null;
    const pts = (p: { time: number; value: number }[]) => p.map((x) => ({ time: t(x.time), value: x.value }));
    s.ema.setData(layers.ema ? pts(data.ema200) : []);
    s.u20.setData(layers.ch20 ? pts(data.upper20) : []); s.l20.setData(layers.ch20 ? pts(data.lower20) : []);
    s.u100.setData(layers.ch100 ? pts(data.upper100) : []); s.l100.setData(layers.ch100 ? pts(data.lower100) : []);
    const narrow = typeof window !== "undefined" && window.innerWidth < 640;
    // merge markers that share a bar and kind (several sleeves often enter on the same breakout candle)
    const groups = new Map<string, typeof data.markers>();
    if (layers.trades) data.markers.forEach((m) => {
      const k = `${m.time}|${m.kind}|${m.side}`;
      groups.set(k, [...(groups.get(k) ?? []), m]);
    });
    const mk: SeriesMarker<Time>[] = [...groups.values()].map((g) => {
      const m = g[0];
      const sleeves = g.map((x) => x.label.split(":")[1]).sort((a, b) => +a - +b).join("·");
      const r = g.reduce((acc, x) => acc + (x.r ?? 0), 0) / g.length;
      const marker: SeriesMarker<Time> = {
        time: t(m.time), position: m.kind === "entry" ? (m.side > 0 ? "belowBar" : "aboveBar") : (m.side > 0 ? "aboveBar" : "belowBar"),
        color: m.kind === "entry" ? css("--info") : r >= 0 ? css("--gain") : css("--loss"),
        shape: m.kind === "entry" ? (m.side > 0 ? "arrowUp" : "arrowDown") : "circle",
        text: narrow ? "" : m.kind === "entry" ? `${m.side > 0 ? "L" : "S"}${g.length > 1 ? "×" + g.length : sleeves}` : `${r >= 0 ? "+" : ""}${r.toFixed(1)}R`,
        size: g.length > 1 ? 1.4 : 1,
      };
      return marker;
    }).sort((a, b) => (a.time as number) - (b.time as number));
    s.candles.setMarkers(mk);
    lines.current.forEach((l) => s.candles.removePriceLine(l));
    lines.current = [];
    if (layers.levels) {
      data.positions.forEach((p) => {
        lines.current.push(s.candles.createPriceLine({ price: p.entry, color: css("--info"), lineWidth: 1, lineStyle: LineStyle.Solid, axisLabelVisible: false, title: `${p.side[0]}${p.sleeve} entry` }));
        lines.current.push(s.candles.createPriceLine({ price: p.stop, color: css("--loss"), lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: `${p.side[0]}${p.sleeve} stop` }));
      });
      data.orders.forEach((o) => lines.current.push(s.candles.createPriceLine({ price: o.price, color: "#9fc72a", lineWidth: 2, lineStyle: LineStyle.Solid, axisLabelVisible: true, title: `${o.side} limit` })));
    }
    chart.current?.timeScale().fitContent();
  }, [data, layers]);

  // live: forming 4h candle from the Binance kline stream + every trade tick
  useEffect(() => {
    const s = series.current.candles;
    if (!s || !kline || kline.symbol !== SYMBOL[asset]) return;
    const bar = { time: Math.floor(kline.openTime / 1000) as UTCTimestamp, open: kline.open, high: kline.high, low: kline.low, close: kline.close };
    if (!lastBar.current || bar.time >= (lastBar.current.time as number)) { s.update(bar); lastBar.current = bar; }
  }, [kline, asset]);
  const tick = ticks[asset];
  useEffect(() => {
    const s = series.current.candles, b = lastBar.current;
    if (!s || !b || !tick) return;
    const nb = { ...b, close: tick.price, high: Math.max(b.high, tick.price), low: Math.min(b.low, tick.price) };
    s.update(nb); lastBar.current = nb;
  }, [tick, asset]);

  const live = tick?.price ?? data?.candles.at(-1)?.close ?? 0;
  const lv = data?.levels;
  const trendUp = lv?.ema200 != null && live > lv.ema200;
  const summary = useMemo(() => {
    if (!lv) return [];
    const src = trendUp ? lv.upper : lv.lower;
    return Object.entries(src).filter(([, v]) => v != null).map(([n, v]) => ({ n, v: v as number, d: (100 * ((v as number) - live)) / live }));
  }, [lv, live, trendUp]);

  return (
    <section id="chart" className="card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
        <div className="flex items-center gap-1 rounded-full bg-soft p-1">
          {ASSETS.map((a) => (
            <button key={a} onClick={() => setAsset(a)} className="relative rounded-full px-4 py-1.5 text-sm font-bold">
              {asset === a && <motion.span layoutId="assetTab" className="absolute inset-0 rounded-full bg-[#121319]" transition={{ type: "spring", stiffness: 400, damping: 32 }} />}
              <span className={`relative ${asset === a ? "text-white" : "text-body"}`}>{a}</span>
            </button>
          ))}
        </div>
        <div className="flex items-baseline gap-3">
          <span className="text-sm font-semibold text-muted">{NAME[asset]} · {SYMBOL[asset]} perp · 4h</span>
          <AnimatedNumber value={live} format={(v) => price(v, asset)} className="text-2xl font-extrabold" />
          {tick && <span className="num text-xs font-semibold text-muted">{tick.latency} ms</span>}
        </div>
      </div>
      <div className="flex flex-wrap gap-2 px-5 pt-3">
        {LAYERS.map(([k, label]) => (
          <button key={k} onClick={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}
            className={`pill border px-3 py-1 text-xs font-semibold transition ${layers[k] ? "border-transparent bg-[#121319] text-white" : "border-line text-body hover:border-body"}`}>
            {label}
          </button>
        ))}
      </div>
      <div className="relative h-[440px] w-full px-2 pb-2 pt-1">
        <div ref={box} className="h-full w-full" />
        <AnimatePresence>
          {!data && (
            <motion.div initial={{ opacity: 1 }} exit={{ opacity: 0 }} className="absolute inset-3 grid place-items-center rounded-2xl skeleton">
              <span className="text-sm font-semibold text-muted">Waiting for engine data…</span>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      {lv && (
        <div className="grid grid-cols-2 gap-px border-t border-line bg-line sm:grid-cols-6">
          <div className="bg-card px-4 py-3">
            <div className="text-[11px] font-bold uppercase tracking-wider text-muted">Trend</div>
            <div className={`text-sm font-extrabold ${trendUp ? "text-gain" : "text-loss"}`}>{trendUp ? "Up · longs only" : "Down · shorts only"}</div>
          </div>
          {summary.map(({ n, v, d }) => (
            <div key={n} className="bg-card px-4 py-3">
              <div className="text-[11px] font-bold uppercase tracking-wider text-muted">{n}-bar {trendUp ? "breakout" : "breakdown"}</div>
              <div className="num text-sm font-extrabold">{price(v, asset)} <span className={`text-xs ${Math.abs(d) < 1 ? "text-lime-deep" : "text-muted"}`}>{d >= 0 ? "+" : ""}{d.toFixed(2)}%</span></div>
            </div>
          ))}
        </div>
      )}
      <ChartKey />
    </section>
  );
}
