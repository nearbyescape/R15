import Constants from "expo-constants";

export const PRODUCT = "KorouX";
/** Backend URL: EXPO_PUBLIC_API_URL wins, then app.json extra.apiUrl. Use your LAN IP on a phone. */
export const API_URL = (process.env.EXPO_PUBLIC_API_URL || (Constants.expoConfig?.extra as any)?.apiUrl || "https://koroux.chaliyaboy.com").replace(/\/$/, "");
export const WS_URL = API_URL.replace(/^http/, "ws") + "/ws";
// Binance split its futures WebSocket into /public, /market and /private; the legacy root paths went silent.
export const BINANCE_WS = "wss://fstream.binance.com/market/stream";
export const ASSETS = ["BTC", "ETH", "GOLD", "SILVER"] as const;
export const SYMBOL: Record<string, string> = { BTC: "BTCUSDT", ETH: "ETHUSDT", GOLD: "XAUUSDT", SILVER: "XAGUSDT" };
export const NAME: Record<string, string> = { BTC: "Bitcoin", ETH: "Ethereum", GOLD: "Gold", SILVER: "Silver" };
export const BAR_SECONDS = 4 * 3600;
