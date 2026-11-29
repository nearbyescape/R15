export const PRODUCT = "TrendPilot";
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");
export const WS_URL = API_URL.replace(/^http/, "ws") + "/ws";
export const BINANCE_WS = "wss://fstream.binance.com/stream";
export const ASSETS = ["BTC", "ETH", "GOLD", "SILVER"] as const;
export const SYMBOL: Record<string, string> = { BTC: "BTCUSDT", ETH: "ETHUSDT", GOLD: "XAUUSDT", SILVER: "XAGUSDT" };
export const NAME: Record<string, string> = { BTC: "Bitcoin", ETH: "Ethereum", GOLD: "Gold", SILVER: "Silver" };
export const BAR_SECONDS = 4 * 3600;
