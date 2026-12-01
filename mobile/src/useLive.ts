import * as Haptics from "expo-haptics";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { connectEngine, get } from "./api";
import { AggTrade, connectBinance } from "./binance";
import { ASSETS, NAME, SYMBOL } from "./config";
import { price } from "./format";
import { playSound, soundFor } from "./notifications";

/** Only signals you act on make a sound or banner: new orders, stop moves and test alerts. */
const ACTIONABLE = new Set(["ORDER", "STOP_MOVE", "TEST"]);
import { pushTrade, TradeBuffer } from "./liveCandles";
import type { Activity, ChartData, Order, Overview, Performance, Position, SignalEvent, Tick } from "./types";

const ASSET_OF: Record<string, string> = Object.fromEntries(Object.entries(SYMBOL).map(([a, s]) => [s, a]));

export function useLive(onSignal?: (e: SignalEvent) => void) {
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
  const buf = useRef<Record<string, Tick>>({});
  const trades = useRef<Record<string, TradeBuffer>>({});          // every trade, for the millisecond tick chart
  const lastAgg = useRef<Record<string, number>>({});
  const lastTradeAt = useRef(0);
  const dirty = useRef(false);
  const lat = useRef<number[]>([]);
  const count = useRef(0);
  const lastWatch = useRef<Record<string, number>>({});
  const chartsRef = useRef(charts); chartsRef.current = charts;
  const posRef = useRef(positions); posRef.current = positions;
  const onSignalRef = useRef(onSignal); onSignalRef.current = onSignal;

  const push = useCallback((a: Activity[]) => setActivity((p) => [...p, ...a].slice(-250)), []);
  const load = useCallback(async () => {
    try {
      const [ov, sg, ps, pf] = await Promise.all([get<Overview>("/api/overview"), get<SignalEvent[]>("/api/signals?limit=40"),
        get<{ positions: Position[]; orders: Order[] }>("/api/positions"), get<Performance>("/api/performance")]);
      setOverview(ov); setSignals(sg); setPositions(ps.positions); setOrders(ps.orders); if (pf?.equity) setPerformance(pf);
      const cs = await Promise.all(ASSETS.map((a) => get<ChartData>(`/api/chart/${a}`).catch(() => null)));
      setCharts(Object.fromEntries(cs.filter(Boolean).map((c) => [c!.asset, c!])));
    } catch { /* engine offline */ }
  }, []);

  useEffect(() => {
    load();
    return connectEngine((m) => {
      if (m.type === "hello") { setActivity((m.activity as Activity[]).map((a) => ({ ...a, origin: "engine" as const }))); if (m.overview?.markets) setOverview((prev) => mergeOverview(prev, m.overview)); }
      else if (m.type === "activity") push([{ ...m.event, origin: "engine" }]);
      else if (m.type === "signal") {
        const ev = m.event as SignalEvent;
        setSignals((s) => [ev, ...s].slice(0, 60));
        if (ACTIONABLE.has(ev.type)) {                     // fills and closes: feed only, no sound or banner
          playSound(soundFor(ev.type)); Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
          onSignalRef.current?.(ev);
        }
      } else if (m.type === "trades") {                    // relayed by the server: [sym, px, qty, T, E, id]
        for (const x of m.t as [string, number, number, number, number, number][])
          handleTrade.current({ symbol: x[0], price: x[1], qty: x[2], tradeTime: x[3], eventTime: x[4], agg: x[5] });
      } else if (m.type === "fresh_start") { setSignals([]); setPositions([]); setOrders([]); load(); }
      else if (m.type === "cycle") { setOverview((prev) => mergeOverview(prev, m.overview)); load(); }
    }, setEngineUp, true);
  }, [load, push]);

  // Live trades arrive two ways: straight from Binance, and relayed by the KorouX server (mobile networks often
  // block Binance). Whichever delivers a trade first wins; the Binance trade id drops the duplicate.
  const handleTrade = useRef<(t: AggTrade) => void>(() => undefined);
  handleTrade.current = (t: AggTrade) => {
    const asset = ASSET_OF[t.symbol];
    if (!asset || t.agg <= (lastAgg.current[t.symbol] ?? -1)) return;
    lastAgg.current[t.symbol] = t.agg;
    const now = Date.now(), latency = Math.max(0, now - t.eventTime);
    lat.current.push(latency); if (lat.current.length > 200) lat.current.shift();
    count.current += 1;
    lastTradeAt.current = now;
    dirty.current = true;
    buf.current[asset] = { price: t.price, prev: buf.current[asset]?.price ?? t.price, ts: t.tradeTime, latency };
    pushTrade((trades.current[asset] ??= { seq: 0, pts: [] }), t.tradeTime, t.price, t.qty, 1500);
    if (now - (lastWatch.current[asset] || 0) > 3000) {
      lastWatch.current[asset] = now;
      const msg = watch(asset, t.price, chartsRef.current[asset], posRef.current);
      push([{ id: `w${now}${asset}`, ts: now, stage: "watch.live", message: msg, asset, duration_ms: latency, level: "info", origin: "live" }]);
    }
  };

  useEffect(() => {
    const dispose = connectBinance(ASSETS.map((a) => SYMBOL[a]), (t) => handleTrade.current(t), () => undefined);
    const fast = setInterval(() => { if (dirty.current) { dirty.current = false; setTicks({ ...buf.current }); } }, 100);
    const slow = setInterval(() => {
      const l = [...lat.current].sort((a, b) => a - b);
      setStats({ tps: count.current, latency: l.length ? l[Math.floor(l.length / 2)] : 0 }); count.current = 0;
      const quiet = Date.now() - lastTradeAt.current;          // "live" means trades are actually arriving
      setFeed(lastTradeAt.current && quiet < 8000 ? "live" : lastTradeAt.current ? "down" : "connecting");
    }, 1000);
    return () => { dispose(); clearInterval(fast); clearInterval(slow); };
  }, []);

  const livePositions = useMemo(() => positions.map((p) => {
    const t = ticks[p.asset]; if (!t) return p;
    const pnl = (p.side === "LONG" ? 1 : -1) * p.qty * (t.price - p.entry);
    return { ...p, mark: t.price, pnl, r: p.risk0 ? pnl / p.risk0 : p.r };   // R vs the initial risk
  }), [positions, ticks]);

  return { overview, signals, positions: livePositions, orders, performance, charts, activity, ticks, trades: trades.current, engineUp, feed, stats, reload: load };
}

function watch(asset: string, px: number, c: ChartData | undefined, positions: Position[]): string {
  if (!c) return `${NAME[asset]} ${price(px, asset)} · waiting for engine levels`;
  const up = c.levels.ema200 != null && px > c.levels.ema200;
  const parts = [`${NAME[asset]} ${price(px, asset)}`, up ? "uptrend" : "downtrend"];
  const lv = Object.entries(up ? c.levels.upper : c.levels.lower).filter(([, v]) => v != null) as [string, number][];
  if (lv.length) {
    const [n, l] = lv.reduce((b, x) => (Math.abs(x[1] - px) < Math.abs(b[1] - px) ? x : b));
    const crossed = up ? px > l : px < l;
    parts.push(crossed ? `beyond ${n}-bar level — fires on 4h close` : `${(Math.abs(l - px) / px * 100).toFixed(2)}% from ${n}-bar ${up ? "breakout" : "breakdown"}`);
  }
  const mine = positions.filter((p) => p.asset === asset);
  if (mine.length) { const n = mine.reduce((a, b) => (Math.abs(b.stop - px) < Math.abs(a.stop - px) ? b : a)); parts.push(`stop ${(Math.abs(n.stop - px) / px * 100).toFixed(2)}% away`); }
  return parts.join(" · ");
}

/** WebSocket overviews are global; keep this user's own settings (capital) from the REST overview. */
function mergeOverview(prev: Overview | null, next: Overview): Overview {
  return { ...next, settings: { ...next.settings, equity: prev?.settings?.equity ?? next.settings?.equity } };
}
