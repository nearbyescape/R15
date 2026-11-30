"use client";
import { AnimatePresence, motion } from "framer-motion";
import { CandlestickData, createChart, IChartApi, IPriceLine, ISeriesApi, LineStyle, LineType, SeriesMarker, Time, UTCTimestamp } from "lightweight-charts";
import { useEffect, useMemo, useRef, useState } from "react";
import { ASSETS, NAME, SYMBOL } from "@/lib/config";
import { price } from "@/lib/format";
import { get } from "@/lib/api";
import { connectKlines } from "@/lib/binance";
import { clipLine, foldTick, Interval, INTERVALS, IV_SECONDS } from "@/lib/liveCandles";
import type { Candles, ChartData, Tick } from "@/lib/types";
import { AnimatedNumber } from "./AnimatedNumber";
import { ChartKey } from "./Learn";

const css = (v: string) => (typeof window === "undefined" ? "#000" : `rgb(${getComputedStyle(document.documentElement).getPropertyValue(v).trim().split(" ").join(",")})`);
type Layer = "ema" | "ch20" | "ch100" | "trades" | "levels";
const LAYERS: [Layer, string][] = [["ema", "EMA 200"], ["ch20", "20-bar channel"], ["ch100", "100-bar channel"], ["trades", "Entries & exits"], ["levels", "Stops & orders"]];

const IV_KEY = "kx.chart.interval";
const savedInterval = (): Interval => {
  try { const v = localStorage.getItem(IV_KEY) as Interval | null; return v && INTERVALS.includes(v) ? v : "15m"; } catch { return "15m"; }
};

export function LiveChart({ charts, ticks }: { charts: Record<string, ChartData>; ticks: Record<string, Tick> }) {
  const [asset, setAsset] = useState<string>("BTC");
  const [interval, setIntervalState] = useState<Interval>("15m");
  const [range, setRange] = useState<{ t0: number; t1: number } | null>(null);   // candles on the chart
  const [source, setSource] = useState<"live" | "engine" | "loading" | "error">("loading");
  const [error, setError] = useState("");
  const [layers, setLayers] = useState<Record<Layer, boolean>>({ ema: true, ch20: true, ch100: true, trades: true, levels: true });
  const box = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const series = useRef<Record<string, ISeriesApi<any>>>({});
  const lines = useRef<IPriceLine[]>([]);
  const lastBar = useRef<CandlestickData | null>(null);
  const data = charts[asset];
  const dataRef = useRef(data);
  dataRef.current = data;
  useEffect(() => setIntervalState(savedInterval()), []);
  useEffect(() => {                                       // "See it on the chart" from a signal card
    const go = (e: Event) => setAsset(String((e as CustomEvent).detail));
    window.addEventListener("kx:chart", go);
    return () => window.removeEventListener("kx:chart", go);
  }, []);
  const chooseInterval = (v: Interval) => { setIntervalState(v); try { localStorage.setItem(IV_KEY, v); } catch { /* private mode */ } };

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

  // candles: a live snapshot from Binance futures, then the candle stream for this market and timeframe
  useEffect(() => {
    const s = series.current.candles;
    if (!s) return;
    let alive = true, opened = 0;
    setSource("loading"); setRange(null); lastBar.current = null;
    s.setData([]);
    const show = (cs: { time: number; open: number; high: number; low: number; close: number }[], fit: boolean) => {
      if (!cs.length) return;
      s.setData(cs.map((c) => ({ ...c, time: c.time as UTCTimestamp })));
      const last = cs[cs.length - 1];
      lastBar.current = { ...last, time: last.time as UTCTimestamp };
      setRange({ t0: cs[0].time, t1: last.time });
      if (fit) chart.current?.timeScale().setVisibleLogicalRange({ from: cs.length - 140, to: cs.length + 4 });
    };
    const load = async (fit: boolean) => {
      try {
        const r = await get<Candles>(`/api/candles/${asset}?interval=${interval}&limit=500`);
        if (!alive) return;
        show(r.candles, fit); setSource(r.source === "engine" ? "engine" : "live"); setError("");
      } catch (e) {
        if (!alive) return;
        const eng = dataRef.current;
        if (interval === "4h" && eng?.candles.length) { show(eng.candles, fit); setSource("engine"); }
        else setSource("error");
        setError((e as Error).message);
      }
    };
    load(true);
    const iv = IV_SECONDS[interval];
    const dispose = connectKlines(SYMBOL[asset], interval, (k) => {
      const b = lastBar.current, t = Math.floor(k.openTime / 1000);
      if (!alive || !b || t < (b.time as number)) return;
      const bar = { time: t as UTCTimestamp, open: k.open, high: k.high, low: k.low, close: k.close };
      s.update(bar); lastBar.current = bar;
      if (t > (b.time as number)) setRange((r) => (r ? { ...r, t1: t } : r));
    }, () => { if (opened++ > 0) load(false); });                   // after a reconnect: refill the gap
    // a quiet market sends no klines; still roll to a new candle on time so the chart never looks stuck
    const roll = setInterval(() => {
      const b = lastBar.current;
      if (!b || Date.now() / 1000 < (b.time as number) + iv) return;
      const nb = foldTick(b as any, b.close, Date.now(), iv);
      if (nb) { s.update({ ...nb, time: nb.time as UTCTimestamp }); lastBar.current = { ...nb, time: nb.time as UTCTimestamp }; setRange((r) => (r ? { ...r, t1: nb.time } : r)); }
    }, 1000);
    return () => { alive = false; dispose(); clearInterval(roll); };
  }, [asset, interval]);

  // the engine's lines, markers, stops and orders (4h), clipped to the candles on screen
  useEffect(() => {
    const s = series.current;
    if (!s.candles) return;
    const t = (x: number) => x as UTCTimestamp;
    const steps = interval === "4h" ? LineType.Simple : LineType.WithSteps;
    // on 1m/15m/1h the price scale follows the candles; far-away 4h levels must not flatten them
    const scale = interval === "4h" ? (orig: () => unknown) => orig() : () => null;
    ["ema", "u20", "l20", "u100", "l100"].forEach((k) => s[k].applyOptions({ lineType: steps, autoscaleInfoProvider: scale as any }));
    const pts = (p: { time: number; value: number }[]) =>
      range ? clipLine(p, range.t0, range.t1).map((x) => ({ time: t(x.time), value: x.value })) : [];
    s.ema.setData(data && layers.ema ? pts(data.ema200) : []);
    s.u20.setData(data && layers.ch20 ? pts(data.upper20) : []); s.l20.setData(data && layers.ch20 ? pts(data.lower20) : []);
    s.u100.setData(data && layers.ch100 ? pts(data.upper100) : []); s.l100.setData(data && layers.ch100 ? pts(data.lower100) : []);
    lines.current.forEach((l) => s.candles.removePriceLine(l));
    lines.current = [];
    if (!data || !range) { s.candles.setMarkers([]); return; }
    const narrow = typeof window !== "undefined" && window.innerWidth < 640;
    const iv = IV_SECONDS[interval];
    // merge markers that share a bar and kind (several sleeves often enter on the same breakout candle)
    const groups = new Map<string, typeof data.markers>();
    if (layers.trades) data.markers.filter((m) => m.time >= range.t0 && m.time <= range.t1).forEach((m) => {
      const k = `${m.time - (m.time % iv)}|${m.kind}|${m.side}`;
      groups.set(k, [...(groups.get(k) ?? []), m]);
    });
    const mk: SeriesMarker<Time>[] = [...groups.values()].map((g) => {
      const m = g[0];
      const sleeves = g.map((x) => x.label.split(":")[1]).sort((a, b) => +a - +b).join("·");
      const r = g.reduce((acc, x) => acc + (x.r ?? 0), 0) / g.length;
      const marker: SeriesMarker<Time> = {
        time: t(m.time - (m.time % iv)), position: m.kind === "entry" ? (m.side > 0 ? "belowBar" : "aboveBar") : (m.side > 0 ? "aboveBar" : "belowBar"),
        color: m.kind === "entry" ? css("--info") : r >= 0 ? css("--gain") : css("--loss"),
        shape: m.kind === "entry" ? (m.side > 0 ? "arrowUp" : "arrowDown") : "circle",
        text: narrow ? "" : m.kind === "entry" ? `${m.side > 0 ? "L" : "S"}${g.length > 1 ? "×" + g.length : sleeves}` : `${r >= 0 ? "+" : ""}${r.toFixed(1)}R`,
        size: g.length > 1 ? 1.4 : 1,
      };
      return marker;
    }).sort((a, b) => (a.time as number) - (b.time as number));
    s.candles.setMarkers(mk);
    if (layers.levels) {
      data.positions.forEach((p) => {
        lines.current.push(s.candles.createPriceLine({ price: p.entry, color: css("--info"), lineWidth: 1, lineStyle: LineStyle.Solid, axisLabelVisible: false, title: `${p.side[0]}${p.sleeve} entry` }));
        lines.current.push(s.candles.createPriceLine({ price: p.stop, color: css("--loss"), lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: `${p.side[0]}${p.sleeve} stop` }));
      });
      data.orders.forEach((o) => lines.current.push(s.candles.createPriceLine({ price: o.price, color: "#9fc72a", lineWidth: 2, lineStyle: LineStyle.Solid, axisLabelVisible: true, title: `${o.side} limit` })));
    }
  }, [data, layers, range, interval]);

  // every trade tick moves the forming candle (and opens the next one on time)
  const tick = ticks[asset];
  useEffect(() => {
    const s = series.current.candles, b = lastBar.current;
    if (!s || !b || !tick) return;
    const nb = foldTick(b as any, tick.price, tick.ts, IV_SECONDS[interval]);
    if (!nb) return;
    const bar = { ...nb, time: nb.time as UTCTimestamp };
    s.update(bar); lastBar.current = bar;
    if (nb.time > (b.time as number)) setRange((r) => (r ? { ...r, t1: nb.time } : r));
  }, [tick, interval]);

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
          <span className="flex items-center gap-1.5 text-sm font-semibold text-muted">
            <span className={`h-2 w-2 rounded-full ${source === "live" ? "animate-pulse bg-gain" : source === "loading" ? "bg-muted" : "bg-loss"}`} />
            {NAME[asset]} · {SYMBOL[asset]} perp · {interval}
          </span>
          <AnimatedNumber value={live} format={(v) => price(v, asset)} className="text-2xl font-extrabold" />
          {tick && <span className="num text-xs font-semibold text-muted">{tick.latency} ms</span>}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2 px-5 pt-3">
        <div className="mr-1 flex items-center gap-0.5 rounded-full bg-soft p-0.5">
          {INTERVALS.map((v) => (
            <button key={v} onClick={() => chooseInterval(v)}
              className={`rounded-full px-3 py-1 text-xs font-extrabold transition ${interval === v ? "bg-card text-ink shadow-sm" : "text-muted hover:text-ink"}`}>{v}</button>
          ))}
        </div>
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
          {(source === "loading" || source === "error") && (
            <motion.div initial={{ opacity: 1 }} exit={{ opacity: 0 }} className="absolute inset-3 grid place-items-center rounded-2xl skeleton">
              <span className="px-6 text-center text-sm font-semibold text-muted">
                {source === "loading" ? "Loading live candles…" : `Live candles unavailable: ${error}. Try 4h, which falls back to the engine's bars.`}
              </span>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      <p className="px-5 pt-2 text-[11px] font-semibold text-muted">
        {source === "engine" ? "Showing the engine's closed 4h bars (the live candle feed is unavailable from the server). "
          : "Live Binance futures candles, updated on every trade. "}
        {interval !== "4h" && "Signals are decided on 4h closes; the lines are the engine's 4h levels."}
      </p>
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
