/**
 * KorouX live alerts (Android). A native foreground service keeps a WebSocket to the KorouX server and posts
 * notifications with KorouX's own channels and sounds. No Firebase, no Google services. Missing on web/iOS:
 * every call is then a no-op and `available` is false.
 */
import { requireOptionalNativeModule } from "expo-modules-core";

interface Native {
  start(baseUrl: string, token: string): boolean;
  stop(): void;
  isRunning(): boolean;
  isEnabled(): boolean;
  setAppVisible(visible: boolean): void;
  isIgnoringBatteryOptimizations(): boolean;
  requestIgnoreBatteryOptimizations(): void;
  ensureChannels(): void;
  notificationsAllowed(): boolean;
  openNotificationSettings(): void;
  playSound(name: string): boolean;
  takeLastCrash(): string | null;
  isPaused(): boolean;
  status(): LiveStatus;
}

export interface LiveStatus { enabled: boolean; paused: boolean; running: boolean; lastConnected: number;
  lastMessage: number; lastAlert: number; lastId: number }

let N: Native | null = null;
try { N = requireOptionalNativeModule<Native>("KorouxLive"); } catch { N = null; }
/** Native calls never throw into the UI: a failing alert service must not take the app down. */
function safe<T>(fn: () => T | undefined, fallback: T): T {
  try { const v = fn(); return v === undefined ? fallback : v; } catch { return fallback; }
}

export const available = !!N;
export const start = (baseUrl: string, token: string) => safe(() => N?.start(baseUrl, token), false);
export const stop = () => { safe(() => N?.stop(), undefined); };
export const isRunning = () => safe(() => N?.isRunning(), false);
export const isEnabled = () => safe(() => N?.isEnabled(), false);
export const setAppVisible = (visible: boolean) => { safe(() => N?.setAppVisible(visible), undefined); };
export const isIgnoringBatteryOptimizations = () => safe(() => N?.isIgnoringBatteryOptimizations(), true);
export const requestIgnoreBatteryOptimizations = () => { safe(() => N?.requestIgnoreBatteryOptimizations(), undefined); };
export const ensureChannels = () => { safe(() => N?.ensureChannels(), undefined); };
export const notificationsAllowed = () => safe(() => N?.notificationsAllowed(), false);
export const openNotificationSettings = () => { safe(() => N?.openNotificationSettings(), undefined); };
export const playSound = (name: "order" | "update") => safe(() => N?.playSound(name), false);
export const takeLastCrash = () => safe(() => N?.takeLastCrash() ?? null, null as string | null);
export const isPaused = () => safe(() => N?.isPaused(), false);
export const status = (): LiveStatus | null => safe(() => N?.status() ?? null, null as LiveStatus | null);
