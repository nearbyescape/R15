import clsx from "clsx";
import { useQuery } from "@tanstack/react-query";
import { Layers } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "@/lib/api";
import { pair, pct, price, stamp, tz } from "@/lib/format";
import { useMeta, usePrices, useRegime, useSignals } from "@/lib/queries";
import { useTheme } from "@/lib/theme";
import type { Signal, Timeframe } from "@/lib/types";
import { Countdown, SideBadge, StrategyChip, TargetPips, Trend } from "@/components/bits";
import { OpenRiskMeter } from "@/components/Risk";
import { TerminalChart, TF_COLOR, TF_LABEL } from "@/components/TerminalChart";

const TIMEFRAMES: Timeframe[] = ["15m", "30m", "1h", "4h", "1d"];
const LEVEL_TFS: Timeframe[] = ["1d", "4h", "1h", "30m", "15m"];
const REFRESH: Record<Timeframe, number> = { "15m": 5_000, "30m": 5_000, "1h": 10_000, "4h": 15_000, "1d": 30_000 };

function useRemembered<T extends string>(key: string, fallback: T): [T, (v: T) => void] {
  const [v, set] = useState<T>(() => {
    try {
      return (localStorage.getItem(key) as T) || fallback;
    } catch {
      return fallback;
    }
  });
  return [v, (x: T) => {
    set(x);
    try {
      localStorage.setItem(key, x);
    } catch {
      /* private mode */
    }
  }];
}

function SymbolBar({ symbols, symbol, onPick, active }: { symbols: string[]; symbol: string; onPick: (s: string) => void; active: Set<string> }) {
  const { data: prices } = usePrices();
  const { data: regime } = useRegime();
  return (
    <div className="flex items-center gap-1 overflow-x-auto border-b border-line bg-surface px-2 py-1.5">
      {symbols.map((s) => {
        const r = regime?.items?.[s];
        const ch = r?.change_24h;
        return (
          <button key={s} onClick={() => onPick(s)}
            className={clsx("flex shrink-0 items-center gap-2 rounded px-2.5 py-1 text-xs transition", s === symbol ? "bg-raised text-ink" : "text-muted hover:bg-raised/60 hover:text-ink")}>
            <span className="font-semibold">{pair(s).replace("/USDT", "")}</span>
            <span className="num">{price(prices?.prices?.[s] ?? r?.close)}</span>
            {ch != null && <span className={clsx("num", ch >= 0 ? "text-long" : "text-short")}>{pct(ch * 100, 1)}</span>}
            {active.has(s) && <span className="h-1.5 w-1.5 rounded-full bg-accent" title="Active signal" />}
          </button>
        );
      })}
    </div>
  );
}

function SidePanel({ symbol, onPick, signals }: { symbol: string; onPick: (s: string) => void; signals: Signal[] }) {
  const { data: meta } = useMeta();
  const { data: regime } = useRegime();
  const r = regime?.items?.[symbol];
  const s = meta?.session;
  return (
    <aside className="flex min-h-0 flex-col border-line bg-surface lg:w-[320px] lg:border-l">
      <div className="border-b border-line p-3">
        <div className="label">Market · {pair(symbol)}</div>
        <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
          <div className="rounded bg-raised p-2"><div className="text-faint">Coin trend</div><div className="mt-0.5 flex items-center gap-1.5"><Trend value={r?.coin ?? 0} /></div></div>
          <div className="rounded bg-raised p-2"><div className="text-faint">BTC trend</div><div className="mt-0.5 flex items-center gap-1.5"><Trend value={r?.btc ?? 0} /></div></div>
          <div className="rounded bg-raised p-2"><div className="text-faint">ATR (4H)</div><div className="num mt-0.5">{r ? pct(r.atr_pct * 100, 2, false) : "—"}</div></div>
          <div className="rounded bg-raised p-2"><div className="text-faint">24h</div><div className={clsx("num mt-0.5", (r?.change_24h ?? 0) >= 0 ? "text-long" : "text-short")}>{r?.change_24h == null ? "—" : pct(r.change_24h * 100)}</div></div>
        </div>
        {s && (
          <div className="mt-2 text-2xs text-muted">
            {meta?.publishing.paused ? <span className="text-warn">New signals paused</span>
              : s.open ? <>Session open · next check <span className="text-ink"><Countdown target={s.next_check} serverTime={meta!.server_time} /></span></>
              : <>Session opens <span className="num text-ink">{stamp(s.next_open)}</span> {tz()}</>}
          </div>
        )}
      </div>
      <div className="space-y-2 border-b border-line px-3 py-2.5">
        <div className="label">Active signals · {signals.length}</div>
        {meta && <OpenRiskMeter rows={signals} risk={meta.risk} />}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        {signals.length === 0 && <p className="p-4 text-xs text-faint">No open signals. Signals arrive at the 4H checks when a setup meets the rules.</p>}
        {signals.map((x) => (
          <button key={x.id} onClick={() => onPick(x.symbol)}
            className={clsx("block w-full border-b border-line/60 px-3 py-2.5 text-left transition hover:bg-raised/70", x.symbol === symbol && "bg-raised/50")}>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold">{pair(x.symbol)}</span>
              <SideBadge side={x.side} />
              <span className="ml-auto"><StrategyChip code={x.strategy} /></span>
            </div>
            <div className="num mt-1 grid grid-cols-3 gap-1 text-2xs text-muted">
              <span>Entry <span className="text-ink">{price(x.entry_price)}</span></span>
              <span>SL <span className="text-short">{price(x.stop_current ?? x.stop_loss)}</span></span>
              <span>TP1 <span className="text-long">{price(x.take_profit)}</span></span>
            </div>
            <div className="mt-1.5 flex items-center justify-between">
              <TargetPips hit={x.targets_hit} total={x.targets.length} />
              <Link to={`/signals/${x.id}`} onClick={(e) => e.stopPropagation()} className="text-2xs text-accent hover:underline">Details</Link>
            </div>
          </button>
        ))}
      </div>
    </aside>
  );
}

/** The trading screen: a chart that fills the window, timeframe and level switches, signals on the side. */
export default function Trade() {
  const { data: meta } = useMeta();
  const { theme } = useTheme();
  const symbols = meta?.universe ?? [];
  const [symbol, setSymbol] = useRemembered<string>("kx-symbol", "BTCUSDT");
  const [tf, setTf] = useRemembered<Timeframe>("kx-tf", "4h");
  const [shownRaw, setShownRaw] = useRemembered<string>("kx-levels", "1d,4h,1h");
  const shown = useMemo(() => shownRaw.split(",").filter((x): x is Timeframe => LEVEL_TFS.includes(x as Timeframe)), [shownRaw]);
  const toggle = (x: Timeframe) => setShownRaw((shown.includes(x) ? shown.filter((y) => y !== x) : [...shown, x]).join(","));
  useEffect(() => {
    if (symbols.length && !symbols.includes(symbol)) setSymbol(symbols[0]);
  }, [symbols.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps

  const candles = useQuery({
    queryKey: ["klines", symbol, tf],
    queryFn: () => api.klines(symbol, tf, 1000),
    refetchInterval: REFRESH[tf],
    placeholderData: (prev, q) => (q?.queryKey[1] === symbol ? prev : undefined),
  });
  const levels = useQuery({ queryKey: ["levels", symbol], queryFn: () => api.levels(symbol), refetchInterval: 60_000 });
  const { data: active } = useSignals({ status: "active", limit: 100 });
  const all = active?.items ?? [];
  const mine = useMemo(() => all.filter((x) => x.symbol === symbol), [all, symbol]);
  const last = candles.data?.[candles.data.length - 1];

  return (
    <div className="flex flex-col lg:h-[calc(100vh-3rem)] lg:flex-row">
      <section className="flex min-h-0 min-w-0 flex-1 flex-col">
        <SymbolBar symbols={symbols} symbol={symbol} onPick={setSymbol} active={new Set(all.map((x) => x.symbol))} />
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-line bg-surface px-3 py-1.5">
          <div className="flex items-baseline gap-2">
            <span className="font-semibold">{pair(symbol)}</span>
            <span className="text-2xs text-faint">Perpetual</span>
            {last && <span className={clsx("num text-sm", last.c >= last.o ? "text-long" : "text-short")}>{price(last.c)}</span>}
          </div>
          <div className="flex items-center gap-0.5">
            {TIMEFRAMES.map((x) => (
              <button key={x} className={clsx("tf", x === tf && "tf-on")} onClick={() => setTf(x)}>{TF_LABEL[x]}</button>
            ))}
          </div>
          <div className="flex items-center gap-1.5 text-2xs text-muted">
            <Layers size={13} className="text-faint" />
            <span className="hidden sm:inline">S/R</span>
            {LEVEL_TFS.map((x) => (
              <button key={x} onClick={() => toggle(x)} title={`${TF_LABEL[x]} support & resistance`}
                className={clsx("flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono transition", shown.includes(x) ? "border-line bg-raised text-ink" : "border-transparent text-faint hover:text-muted")}>
                <span className="h-0.5 w-3 rounded" style={{ background: TF_COLOR[x], opacity: shown.includes(x) ? 1 : 0.35 }} />
                {TF_LABEL[x]}
              </button>
            ))}
          </div>
          {last && (
            <div className="num ml-auto hidden gap-3 text-2xs text-muted xl:flex">
              <span>O <span className="text-ink">{price(last.o)}</span></span>
              <span>H <span className="text-ink">{price(last.h)}</span></span>
              <span>L <span className="text-ink">{price(last.l)}</span></span>
              <span>C <span className="text-ink">{price(last.c)}</span></span>
            </div>
          )}
        </div>
        <div className="relative h-[65vh] min-h-[320px] lg:h-auto lg:flex-1">
          {candles.data?.length ? (
            <TerminalChart key={`${symbol}|${tf}`} candles={candles.data} levels={levels.data} shown={shown} signals={mine} theme={theme} />
          ) : (
            <div className="absolute inset-0 grid place-items-center text-xs text-faint">{candles.isError ? "Market data unavailable, retrying…" : "Loading chart…"}</div>
          )}
          <div className="pointer-events-none absolute bottom-2 left-3 text-2xs text-faint">Drag to move · scroll or pinch to zoom · double-click the price scale to reset</div>
        </div>
      </section>
      <SidePanel symbol={symbol} onPick={setSymbol} signals={all} />
    </div>
  );
}
