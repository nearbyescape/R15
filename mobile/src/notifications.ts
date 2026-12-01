/**
 * Alerts without Firebase. On Android a native foreground service (modules/koroux-live) keeps a connection to
 * the KorouX server and posts notifications with KorouX's own channels and sounds; nothing goes through Google.
 * Nothing is requested at install: permission is asked only when the user taps "Enable notifications".
 *
 *   orders   koroux_order.wav   new orders, fills, test alerts
 *   updates  koroux_update.wav  stop moves, closed trades
 */
import { Audio } from "expo-av";
import { PermissionsAndroid, Platform } from "react-native";
import * as Live from "../modules/koroux-live";
import { API_URL } from "./config";
import { getToken } from "./session";

export type SoundKind = "order" | "update";
export const soundFor = (type?: string): SoundKind => (type === "STOP_MOVE" || type === "CLOSED" ? "update" : "order");

export const ensureChannels = () => Live.ensureChannels();

/** Asks for the notification permission (Android 13+ shows the system prompt; older versions allow by default). */
async function askPermission(): Promise<"granted" | "denied" | "blocked"> {
  if (Live.notificationsAllowed()) return "granted";
  if (Platform.OS === "android" && Number(Platform.Version) >= 33) {
    const r = await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.POST_NOTIFICATIONS);
    if (r === PermissionsAndroid.RESULTS.GRANTED) return "granted";
    return r === PermissionsAndroid.RESULTS.NEVER_ASK_AGAIN ? "blocked" : "denied";
  }
  return Live.notificationsAllowed() ? "granted" : "blocked";        // switched off in Android Settings
}

/** True when live alerts are on and allowed (never prompts). */
export async function notificationsOn(): Promise<boolean> {
  return Live.notificationsAllowed() && Live.isEnabled();
}

export async function enableNotifications(): Promise<{ ok: boolean; reason?: string; battery?: boolean }> {
  if (!Live.available) return { ok: false, reason: "Live alerts need the Android app." };
  const status = await askPermission();
  if (status === "blocked") Live.openNotificationSettings();
  if (status !== "granted") return { ok: false, reason: "Notifications are off for KorouX. Allow them in Android Settings → Apps → KorouX → Notifications, then tap Enable again." };
  ensureChannels();
  const token = getToken();
  if (!token) return { ok: false, reason: "Please sign in again." };
  Live.start(API_URL, token);
  return { ok: true, battery: Live.isIgnoringBatteryOptimizations() };
}

/** On launch: if alerts were on, make sure the service runs with the current session (never prompts). */
/** On launch and whenever the app comes to the front: if alerts were on, or paused because the session ended
 *  (signed in again since), make sure the service runs with the current session. Never prompts. */
export async function resumeLiveAlerts() {
  const token = getToken();
  if (!Live.available || !token || !(Live.isEnabled() || Live.isPaused())) return;
  if (Live.notificationsAllowed()) Live.start(API_URL, token);
}

export const alertStatus = () => Live.status();

export const stopLiveAlerts = () => Live.stop();
export const setAppVisible = (v: boolean) => Live.setAppVisible(v);
export const batteryExempt = () => Live.isIgnoringBatteryOptimizations();
export const askBatteryExemption = () => Live.requestIgnoreBatteryOptimizations();
export const openAlertSettings = () => Live.openNotificationSettings();

const sounds: Partial<Record<SoundKind, Audio.Sound>> = {};
const FILES = { order: require("../assets/sounds/koroux_order.wav"), update: require("../assets/sounds/koroux_update.wav") };

/** Plays a signature sound in-app (previews and signals that arrive while the app is open). On Android it plays
 *  natively on the notification volume, like a real alert (expo-av would use the media volume, often muted). */
export async function playSound(kind: SoundKind = "order") {
  if (Live.available && Live.playSound(kind)) return;
  try {
    if (!sounds[kind]) sounds[kind] = (await Audio.Sound.createAsync(FILES[kind])).sound;
    await sounds[kind]!.setPositionAsync(0);
    await sounds[kind]!.playAsync();
  } catch { /* audio unavailable */ }
}
