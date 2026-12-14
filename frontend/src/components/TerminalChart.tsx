import { useEffect, useRef } from "react";
import {
  CandlestickSeries,
  ColorType,
  createChart,
  CrosshairMode,
  HistogramSeries,
  LineStyle,
  type IChartApi,
  type IPriceLine,
  type ISeriesApi,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import type { Candle, Levels, Signal, Timeframe } from "@/lib/types";

/** One colour per timeframe for the support / resistance lines (legend in the toolbar uses the same). */
export const TF_COLOR: Record<Timeframe, string> = {
  "1d": "#a78bfa",
  "4h": "#38bdf8",
  "1h": "#fbbf24",
  "30m": "#34d399",
  "15m": "#f472b6",
};
export const TF_LABEL: Record<Timeframe, string> = { "15m": "15m", "30m": "30m", "1h": "1H", "4h": "4H", "1d": "1D" };
const TF_WIDTH: Record<Timeframe, 1 | 2 | 3> = { "1d": 3, "4h": 2, "1h": 2, "30m": 1, "15m": 1 };

function css(name: string, alpha = 1): string {
  const [r, g, b] = getComputedStyle(document.documentElement).getPropertyValue(`--${name}`).trim().split(/\s+/);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function precision(p: number) {
  const digits = p >= 1000 ? 2 : p >= 100 ? 2 : p >= 1 ? 4 : p >= 0.01 ? 5 : 7;
  return { type: "price" as const, precision: digits, minMove: 1 / 10 ** digits };
}

/**
 * Full-height candlestick chart: drag to move through time, scroll / pinch to zoom, double-click the
 * price axis to reset. New candles stream in without moving the view the member is looking at.
 */
export function TerminalChart({ candles, levels, shown, signals, theme }: {
  candles: Candle[];
  levels?: Levels;
  shown: Timeframe[];
  signals: Signal[];
  theme: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const price = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volume = useRef<ISeriesApi<"Histogram"> | null>(null);
  const lines = useRef<IPriceLine[]>([]);
  const loaded = useRef<{ first: number; count: number; last: number } | null>(null);

  // create the chart once per mount (symbol / timeframe changes remount through the parent's key)
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const c = createChart(el, {
      width: el.clientWidth,
      height: el.clientHeight,
      layout: {
        background: { type: ColorType.Solid, color: css("bg") },
        textColor: css("muted"),
        fontFamily: "'JetBrains Mono Variable', ui-monospace, monospace",
        fontSize: 11,
        attributionLogo: false,
      },
      grid: { vertLines: { color: css("line", 0.35) }, horzLines: { color: css("line", 0.35) } },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: css("faint"), labelBackgroundColor: css("raised") },
        horzLine: { color: css("faint"), labelBackgroundColor: css("raised") },
      },
      rightPriceScale: { borderColor: css("line"), scaleMargins: { top: 0.08, bottom: 0.18 } },
      timeScale: { borderColor: css("line"), timeVisible: true, secondsVisible: false, rightOffset: 8, barSpacing: 8 },
      kineticScroll: { mouse: true, touch: true },
      handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true },
      handleScale: { axisPressedMouseMove: true, mouseWheel: true, pinch: true, axisDoubleClickReset: true },
      localization: {
        locale: "en-US",
        timeFormatter: (t: Time) => new Date(Number(t) * 1000).toISOString().slice(5, 16).replace("T", " "),
      },
    });
    chart.current = c;
    price.current = c.addSeries(CandlestickSeries, {
      upColor: css("long"), downColor: css("short"), borderVisible: false,
      wickUpColor: css("long"), wickDownColor: css("short"),
    });
    volume.current = c.addSeries(HistogramSeries, { priceScaleId: "vol", priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false });
    c.priceScale("vol").applyOptions({ scaleMargins: { top: 0.86, bottom: 0 } });
    const ro = new ResizeObserver(() => c.applyOptions({ width: el.clientWidth, height: el.clientHeight }));
    ro.observe(el);
    return () => {
      ro.disconnect();
      c.remove();
      chart.current = price.current = volume.current = null;
      lines.current = [];
      loaded.current = null;
    };
  }, [theme]);

  const candlesIn = candles;
  // candles: the first load sets everything; refreshes only touch the newest candles so a member who
  // dragged back in time stays where they are
  useEffect(() => {
    const p = price.current, v = volume.current;
    if (!p || !v || !candlesIn.length) return;
    const bar = (k: Candle) => ({ time: k.t as UTCTimestamp, open: k.o, high: k.h, low: k.l, close: k.c });
    const vol = (k: Candle) => ({ time: k.t as UTCTimestamp, value: k.v, color: k.c >= k.o ? css("long", 0.35) : css("short", 0.35) });
    // the chart library refuses times out of order or repeated: keep one candle per time, oldest first
    const byTime = new Map<number, Candle>();
    for (const k of candlesIn) byTime.set(k.t, k);
    const candles = [...byTime.values()].sort((a, b) => a.t - b.t);
    const prev = loaded.current;
    const last = candles[candles.length - 1].t;
    const full = () => {
      p.applyOptions({ priceFormat: precision(candles[candles.length - 1].c) });
      p.setData(candles.map(bar));
      v.setData(candles.map(vol));
    };
    // A refresh may only touch the newest candles when it continues the data already shown: same start,
    // no fewer candles and not ending earlier. Anything else (another coin or timeframe) reloads it all.
    if (!prev || candles[0].t !== prev.first || candles.length < prev.count - 2 || last < prev.last) {
      full();
      if (!prev) chart.current?.timeScale().scrollToRealTime();
    } else {
      try {
        for (const k of candles.slice(-3)) {
          if (k.t < prev.last) continue;  // already drawn and settled
          p.update(bar(k));
          v.update(vol(k));
        }
      } catch {
        full();
      }
    }
    loaded.current = { first: candles[0].t, count: candles.length, last };
  }, [candles, theme]);

  // support / resistance and the active signals' levels as price lines
  useEffect(() => {
    const p = price.current;
    if (!p) return;
    for (const l of lines.current) p.removePriceLine(l);
    lines.current = [];
    const add = (priceAt: number, color: string, title: string, style: LineStyle, width: 1 | 2 | 3 = 1) =>
      lines.current.push(p.createPriceLine({ price: priceAt, color, lineWidth: width, lineStyle: style, axisLabelVisible: true, title }));
    if (levels) {
      for (const tf of shown) {
        const lv = levels.timeframes[tf];
        if (!lv) continue;
        lv.resistance.forEach((x) => add(x.price, TF_COLOR[tf], `${TF_LABEL[tf]} R`, LineStyle.Dashed, TF_WIDTH[tf]));
        lv.support.forEach((x) => add(x.price, TF_COLOR[tf], `${TF_LABEL[tf]} S`, LineStyle.Solid, TF_WIDTH[tf]));
      }
    }
    for (const s of signals) {
      add(s.entry_price, css("accent"), `${s.side} entry`, LineStyle.Dashed, 2);
      add(s.stop_current ?? s.stop_loss, css("short"), s.trail?.on ? "Trail SL" : "SL", LineStyle.Solid, 2);
      s.targets.forEach((t) => add(t.price, css("long", t.hit_at ? 1 : 0.85), `TP${t.n}`, t.hit_at ? LineStyle.Solid : LineStyle.Dotted, 2));
    }
  }, [levels, shown, signals, candles.length > 0, theme]);

  return <div ref={ref} className="absolute inset-0" />;
}
