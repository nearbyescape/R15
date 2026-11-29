/** Plain-language explanations shared by the chart key, activity feed and Learn screen. */
export const CHART_KEY: [string, string, string][] = [
  ["#2350BE", "Blue line · EMA 200", "Trend filter. Above it the system only buys (long); below it, it only sells short."],
  ["#9FC72A", "Green dashed · 20-bar channel", "Highest high / lowest low of the last 20 candles (≈3 days): the fastest entry trigger."],
  ["#8A8C97", "Grey dotted · 100-bar channel", "The slowest trigger (≈17 days). The system also uses 35, 55 and 75-bar levels."],
  ["#C0193F", "Red dashed · your stop", "Exit level. It ratchets toward the channel midline at every 4h close, never back."],
  ["#9FC72A", "Green solid · limit order", "Entry price for the next candle. Cancel it if not filled before the next close."],
  ["#2350BE", "▲ ▼ triangles", "Entries: up = long, down = short."],
  ["#0A7A45", "● dots", "Exits: green = profit, red = loss."],
];
export const STAGE_KEY: Record<string, string> = {
  "cycle.start": "A new 4-hour candle closed; a full check starts.",
  "data.fetch": "Latest closed candles downloaded from Binance futures.",
  "data.fallback": "Live API unreachable, so the public archive was used.",
  "iv.size": "Options-market volatility turned into a size multiplier.",
  signals: "EMA 200 and the 5 breakout channels computed; breakouts checked.",
  portfolio: "Paper account replayed to know exactly what is open.",
  risk: "Safety caps checked: total risk and leverage.",
  orders: "Limit orders for the next candle prepared.",
  diff: "New orders, fills, stop moves and exits found.",
  notify: "Alerts sent to phones and browsers.",
  "cycle.done": "Check finished.",
  watch: "Waiting for the next candle.",
  "watch.live": "Live price vs. breakout levels and your stops.",
};
export const STEPS: [string, string][] = [
  ["Read the trend", "Every 4 hours: is price above or below its 200-candle average? That decides long-only or short-only."],
  ["Wait for a breakout", "Enter when a candle closes beyond the 20, 35, 55, 75 or 100-candle high/low: five independent sleeves."],
  ["Size the risk", "Each sleeve risks a fixed share of your capital between entry and stop, adjusted for volatility."],
  ["Place a limit order", "Use the shown price. It's valid only until the next 4h close."],
  ["Ratchet the stop", "After each close the stop moves toward the channel midline, never backwards."],
  ["Let the stop exit", "No fixed target: keep trades open until the stop is hit. A few long trends pay for many small losses."],
];
