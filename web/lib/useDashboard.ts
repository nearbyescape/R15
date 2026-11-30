"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { connectEngine, get } from "./api";
import { AggTrade, connectBinance } from "./binance";
import { ASSETS, NAME, SYMBOL } from "./config";
import { notify } from "./alerts";
import { pushTrade, TradeBuffer } from "./liveCandles";
import { price } from "./format";
import type { Activity, ChartData, Order, Overview, Performance, Position, SignalEvent, Tick } from "./types";

const ASSET_OF: Record<string, string> = Object.fromEntries(Object.entries(SYMBOL).map(([a, s]) => [s, a]));
const MAX_ACTIVITY = 400;

export function useDashboard() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [signals, setSignals] = useState<SignalEvent[]>([]);
  const [positions, setPositions] = useState<Position[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [performance, setPerformance] = useState<Performance | null>(null);
  const [charts, setCharts] = useState<Record<string, ChartData>>({});
  const [activity, setActivity] = useState<Activity[]>([]);
  const [ticks, setTicks] = useState<Record<string, Tick>>({});
  const [engineUp, setEngineUp] = useState(false);
  const [feed, setFeed] = useState<"live" | "connecting" | "down">("connecting");
  const [stats, setStats] = useState({ tps: 0, latency: 0 });

  const tickBuf = useRef<Record<string, Tick>>({});
  const trades = useRef<Record<string, TradeBuffer>>({});            // every trade, for the millisecond tick chart
  const lastAgg = useRef<Record<string, number>>({});                 // newest Binance trade id per market
  const lastTradeAt = useRef(0);
  const dirty = useRef(false);
  const latencies = useRef<number[]>([]);
  const tradeCount = useRef(0);
  const lastWatch = useRef<Record<string, number>>({});
  const chartsRef = useRef(charts);
  const positionsRef = useRef(positions);
  chartsRef.current = charts;
  positionsRef.current = positions;

  const pushActivity = useCallback((items: Activity[]) => {
    setActivity((prev) => [...prev, ...items].slice(-MAX_ACTIVITY));
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [ov, sg, ps, pf] = await Promise.all([
        get<Overview>("/api/overview"), get<SignalEvent[]>("/api/signals?limit=40"),
        get<{ positions: Position[]; orders: Order[] }>("/api/positions"), get<Performance>("/api/performance"),
      ]);
      setOverview(ov); setSignals(sg); setPositions(ps.positions); setOrders(ps.orders);
      if (pf && pf.equity) setPerformance(pf);
      const cs = await Promise.all(ASSETS.map((a) => get<ChartData>(`/api/chart/${a}`).catch(() => null)));
      setCharts(Object.fromEntries(cs.filter(Boolean).map((c) => [c!.asset, c!])));
    } catch { /* engine offline: live market data still works */ }
  }, []);

  // backend: REST snapshot + WebSocket for activity, signals and cycle summaries
  useEffect(() => {
    loadAll();
    return connectEngine((m) => {
      if (m.type === "hello") {
        setActivity((m.activity as Activity[]).map((a) => ({ ...a, origin: "engine" as const })));
        if (m.overview?.markets) setOverview((prev) => mergeOverview(prev, m.overview));
      } else if (m.type === "activity") {
        pushActivity([{ ...m.event, origin: "engine" }]);
      } else if (m.type === "signal") {
        const ev = m.event as SignalEvent;
        setSignals((s) => [ev, ...s].slice(0, 60));
        notify(ev.title, ev.body, ev.type);
      } else if (m.type === "fresh_start") {              // super admin restarted the paper account
        setSignals([]); setPositions([]); setOrders([]);
        loadAll();
      } else if (m.type === "trades") {                   // trades relayed by the server: [sym, px, qty, T, E, id]
        for (const x of m.t as [string, number, number, number, number, number][])
          handleTrade.current({ symbol: x[0], price: x[1], qty: x[2], tradeTime: x[3], eventTime: x[4], agg: x[5] });
      } else if (m.type === "cycle") {
        setOverview((prev) => mergeOverview(prev, m.overview));
        loadAll();
      }
    }, setEngineUp, true);
  }, [loadAll, pushActivity]);

  // Live trades arrive two ways: straight from Binance, and relayed by the KorouX server (for networks that
  // block Binance). Whichever delivers a trade first wins; the Binance trade id drops the duplicate.
  const handleTrade = useRef<(t: AggTrade) => void>(() => undefined);
  handleTrade.current = (t: AggTrade) => {
    const asset = ASSET_OF[t.symbol];
    if (!asset || t.agg <= (lastAgg.current[t.symbol] ?? -1)) return;
    lastAgg.current[t.symbol] = t.agg;
    const now = Date.now();
    const latency = Math.max(0, now - t.eventTime);
    latencies.current.push(latency);
    if (latencies.current.length > 200) latencies.current.shift();
    tradeCount.current += 1;
    lastTradeAt.current = now;
    dirty.current = true;
    const prev = tickBuf.current[asset]?.price ?? t.price;
    tickBuf.current[asset] = { price: t.price, prev, ts: t.tradeTime, latency };
    pushTrade((trades.current[asset] ??= { seq: 0, pts: [] }), t.tradeTime, t.price, t.qty);
    // "what the machine is watching": distance to breakout triggers and stops, every 2.5 s per asset
    if (now - (lastWatch.current[asset] || 0) > 2500) {
      lastWatch.current[asset] = now;
      const msg = watchMessage(asset, t.price, chartsRef.current[asset], positionsRef.current);
      if (msg) pushActivity([{ id: `w${now}${asset}`, ts: now, stage: "watch.live", message: msg, asset,
        duration_ms: latency, level: "info", origin: "live" }]);
    }
  };

  useEffect(() => {
    const dispose = connectBinance(ASSETS.map((a) => SYMBOL[a]), (t) => handleTrade.current(t), () => undefined);
    let raf = 0;
    const flush = () => {                                   // repaint prices on the next frame after any trade
      if (dirty.current) { dirty.current = false; setTicks({ ...tickBuf.current }); }
      raf = requestAnimationFrame(flush);
    };
    raf = requestAnimationFrame(flush);
    const iv = setInterval(() => {
      const l = [...latencies.current].sort((a, b) => a - b);
      setStats({ tps: tradeCount.current, latency: l.length ? l[Math.floor(l.length / 2)] : 0 });
      tradeCount.current = 0;
      const quiet = Date.now() - lastTradeAt.current;          // "live" means trades are actually arriving
      setFeed(lastTradeAt.current && quiet < 8000 ? "live" : lastTradeAt.current ? "down" : "connecting");
    }, 1000);
    return () => { dispose(); cancelAnimationFrame(raf); clearInterval(iv); };
  }, []);

  const livePositions = useMemo(() => positions.map((p) => {
    const t = ticks[p.asset];
    if (!t) return p;
    const dir = p.side === "LONG" ? 1 : -1;
    const pnl = dir * p.qty * (t.price - p.entry);
    return { ...p, mark: t.price, pnl, r: p.risk0 ? pnl / p.risk0 : p.r };   // R vs the initial risk, not the moved stop
  }), [positions, ticks]);

  return { overview, signals, positions: livePositions, orders, performance, charts, activity, ticks, engineUp,
    feed, stats, trades: trades.current, reload: loadAll };
}

function watchMessage(asset: string, px: number, c: ChartData | undefined, positions: Position[]): string | null {
  if (!c) return `${NAME[asset]} ${price(px, asset)} · waiting for engine levels`;
  const ema = c.levels.ema200;
  const up = ema != null && px > ema;
  const parts = [`${NAME[asset]} ${price(px, asset)}`, up ? "uptrend (above EMA200)" : "downtrend (below EMA200)"];
  const levels = Object.entries(up ? c.levels.upper : c.levels.lower).filter(([, v]) => v != null) as [string, number][];
  if (levels.length) {
    const [n, lvl] = levels.reduce((best, cur) => (Math.abs(cur[1] - px) < Math.abs(best[1] - px) ? cur : best));
    const dist = (100 * (lvl - px)) / px;
    const crossed = up ? px > lvl : px < lvl;
    parts.push(crossed ? `beyond ${n}-bar ${up ? "breakout" : "breakdown"} ${price(lvl, asset)} — signal fires on 4h close`
      : `${Math.abs(dist).toFixed(2)}% from ${n}-bar ${up ? "breakout" : "breakdown"} ${price(lvl, asset)}`);
  }
  const mine = positions.filter((p) => p.asset === asset);
  if (mine.length) {
    const nearest = mine.reduce((a, b) => (Math.abs(b.stop - px) < Math.abs(a.stop - px) ? b : a));
    parts.push(`${mine.length} open, nearest stop ${(Math.abs(nearest.stop - px) / px * 100).toFixed(2)}% away`);
  }
  return parts.join(" · ");
}

/** WebSocket overviews are global; keep this user's own settings (capital) from the REST overview. */
function mergeOverview(prev: Overview | null, next: Overview): Overview {
  return { ...next, settings: { ...next.settings, equity: prev?.settings?.equity ?? next.settings?.equity } };
}
