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
}

const N = requireOptionalNativeModule<Native>("KorouxLive");

export const available = !!N;
export const start = (baseUrl: string, token: string) => N?.start(baseUrl, token) ?? false;
export const stop = () => N?.stop();
export const isRunning = () => N?.isRunning() ?? false;
export const isEnabled = () => N?.isEnabled() ?? false;
export const setAppVisible = (visible: boolean) => N?.setAppVisible(visible);
export const isIgnoringBatteryOptimizations = () => N?.isIgnoringBatteryOptimizations() ?? true;
export const requestIgnoreBatteryOptimizations = () => N?.requestIgnoreBatteryOptimizations();
export const ensureChannels = () => N?.ensureChannels();
export const notificationsAllowed = () => N?.notificationsAllowed() ?? false;
export const openNotificationSettings = () => N?.openNotificationSettings();
