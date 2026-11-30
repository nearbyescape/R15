export const PRODUCT = "KorouX";
/** Empty = same origin (the API serves the built web app). Set NEXT_PUBLIC_API_URL for local dev. */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
export const wsUrl = () => {
  const base = API_URL || (typeof window !== "undefined" ? window.location.origin : "");
  return base.replace(/^http/, "ws") + "/ws";
};
// Binance split its futures WebSocket into /public, /market and /private; the legacy root paths went silent.
export const BINANCE_WS = "wss://fstream.binance.com/market/stream";
export const ASSETS = ["BTC", "ETH", "GOLD", "SILVER"] as const;
export const SYMBOL: Record<string, string> = { BTC: "BTCUSDT", ETH: "ETHUSDT", GOLD: "XAUUSDT", SILVER: "XAGUSDT" };
export const NAME: Record<string, string> = { BTC: "Bitcoin", ETH: "Ethereum", GOLD: "Gold", SILVER: "Silver" };
export const BAR_SECONDS = 4 * 3600;
