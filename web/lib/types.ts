export type Asset = "BTC" | "ETH" | "GOLD" | "SILVER";

export interface Market { asset: Asset; symbol: string; name: string; price: number; change_24h_pct: number;
  trend: "up" | "down"; open_sleeves: number; spark: number[] }
export interface Overview { settings: { equity: number; risk_level: string }; source: string; last_cycle?: number;
  equity_paper?: number; positions?: number; orders?: number; markets: Market[]; paper_start?: number;
  fresh_start?: { at: number; by: string } | null }
export interface Activity { id: number | string; ts: number; stage: string; message: string; asset?: string | null;
  duration_ms?: number | null; level: "info" | "warn" | "error"; origin?: "engine" | "live" }
export interface Position { label: string; asset: Asset; symbol: string; sleeve: number; side: "LONG" | "SHORT";
  entry: number; stop: number; mark: number; qty: number; notional: number; pnl: number; r: number; risk0: number; opened: number;
  bars_held: number; hold_median_h: number; hold_p75_h: number; hold_p90_h: number; hold_sample: number;
  typical_exit: number; review_by: number; next_stop_update: number; risk_to_stop: number; locked_in: boolean }
export interface Order { label: string; asset: Asset; symbol: string; sleeve: number; side: "LONG" | "SHORT";
  price: number; stop: number; qty: number; notional: number; risk_usdt: number; stop_pct: number; expires: number;
  model_mult?: number; model_rating?: "strong" | "average" | "weak"; model_applied?: boolean }
export interface SignalEvent { id?: number; ts: number; type: "ORDER" | "FILLED" | "STOP_MOVE" | "CLOSED" | "TEST";
  asset: Asset; label: string; title: string; body: string; side?: string; price?: number; stop?: number;
  r?: number; demo?: boolean; symbol?: string; sleeve?: number; qty?: number; notional?: number; risk_usdt?: number;
  stop_pct?: number; expires?: number; entry?: number; mark?: number; pnl?: number; prev_stop?: number; exit?: number;
  reason?: string; risk0?: number; opened?: number; hold_median_h?: number; hold_p90_h?: number; typical_exit?: number;
  review_by?: number; locked_in?: boolean; model_mult?: number; model_rating?: "strong" | "average" | "weak"; model_applied?: boolean }
export interface Point { time: number; value: number }
export interface Candle { time: number; open: number; high: number; low: number; close: number }
export interface Marker { time: number; kind: "entry" | "exit"; side: number; price: number; r?: number; label: string }
export interface ChartData { asset: Asset; symbol: string; name: string; candles: Candle[]; ema200: Point[];
  upper20: Point[]; lower20: Point[]; upper100: Point[]; lower100: Point[]; markers: Marker[];
  positions: Position[]; orders: Order[];
  levels: { upper: Record<string, number | null>; lower: Record<string, number | null>; ema200: number | null } }
export interface Trade { label: string; asset: Asset; side: number; entry_time: number; exit_time: number;
  entry: number; exit: number; r: number; reason: string }
export interface Performance { equity: Point[]; start: number; start_equity: number; equity_now: number;
  return_pct: number; max_dd_pct: number; sharpe: number; trades: number; win_rate_pct: number;
  profit_factor: number; recent_trades: Trade[] }
export interface Candles { asset: Asset; symbol: string; interval: string; source: string; candles: Candle[] }
export interface Tick { price: number; prev: number; ts: number; latency: number }
export interface Me { username: string; role: "super_admin" | "user"; equity: number; created: number; invited_by?: string | null; scale: number }
