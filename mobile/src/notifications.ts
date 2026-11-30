/**
 * Alerts without Firebase. On Android a native foreground service (modules/koroux-live) keeps a connection to
 * the KorouX server and posts notifications with KorouX's own channels and sounds; nothing goes through Google.
 * Nothing is requested at install: permission is asked only when the user taps "Enable notifications".
 *
 *   orders   koroux_order.wav   new orders, fills, test alerts
 *   updates  koroux_update.wav  stop moves, closed trades
 */
import { Audio } from "expo-av";
import * as Notifications from "expo-notifications";
import { Platform } from "react-native";
import * as Live from "../modules/koroux-live";
import { API_URL } from "./config";
import { getToken } from "./session";

export type SoundKind = "order" | "update";
export const soundFor = (type?: string): SoundKind => (type === "STOP_MOVE" || type === "CLOSED" ? "update" : "order");

Notifications.setNotificationHandler({
  handleNotification: async () => ({ shouldShowAlert: true, shouldPlaySound: true, shouldSetBadge: false }),
});

export async function ensureChannels() {
  if (Platform.OS !== "android") return;
  await Notifications.setNotificationChannelAsync("orders", {
    name: "New orders", description: "New orders and fills: act on these", importance: Notifications.AndroidImportance.MAX,
    sound: "koroux_order.wav", vibrationPattern: [0, 90, 60, 90, 60, 260], lightColor: "#C8EE55", enableVibrate: true,
    lockscreenVisibility: Notifications.AndroidNotificationVisibility.PUBLIC,
  });
  await Notifications.setNotificationChannelAsync("updates", {
    name: "Trade updates", description: "Stop moves and closed trades", importance: Notifications.AndroidImportance.HIGH,
    sound: "koroux_update.wav", vibrationPattern: [0, 70], enableVibrate: true,
    lockscreenVisibility: Notifications.AndroidNotificationVisibility.PUBLIC,
  });
}

/** True when live alerts are on and allowed (never prompts). */
export async function notificationsOn(): Promise<boolean> {
  const { status } = await Notifications.getPermissionsAsync();
  return status === "granted" && Live.isEnabled();
}

export async function enableNotifications(): Promise<{ ok: boolean; reason?: string; battery?: boolean }> {
  if (!Live.available) return { ok: false, reason: "Live alerts need the Android app." };
  let { status } = await Notifications.getPermissionsAsync();
  if (status !== "granted") status = (await Notifications.requestPermissionsAsync()).status;
  if (status !== "granted") return { ok: false, reason: "Notifications were not allowed. Turn them on in Android Settings → Apps → KorouX → Notifications." };
  await ensureChannels();
  const token = getToken();
  if (!token) return { ok: false, reason: "Please sign in again." };
  Live.start(API_URL, token);
  return { ok: true, battery: Live.isIgnoringBatteryOptimizations() };
}

/** On launch: if alerts were on, make sure the service runs with the current session (never prompts). */
export async function resumeLiveAlerts() {
  const token = getToken();
  if (!Live.available || !token || !Live.isEnabled()) return;
  const { status } = await Notifications.getPermissionsAsync();
  if (status === "granted") Live.start(API_URL, token);
}

export const stopLiveAlerts = () => Live.stop();
export const setAppVisible = (v: boolean) => Live.setAppVisible(v);
export const batteryExempt = () => Live.isIgnoringBatteryOptimizations();
export const askBatteryExemption = () => Live.requestIgnoreBatteryOptimizations();

const sounds: Partial<Record<SoundKind, Audio.Sound>> = {};
const FILES = { order: require("../assets/sounds/koroux_order.wav"), update: require("../assets/sounds/koroux_update.wav") };

/** Plays a signature sound in-app (previews and signals that arrive while the app is open). */
export async function playSound(kind: SoundKind = "order") {
  try {
    if (!sounds[kind]) sounds[kind] = (await Audio.Sound.createAsync(FILES[kind])).sound;
    await sounds[kind]!.setPositionAsync(0);
    await sounds[kind]!.playAsync();
  } catch { /* audio unavailable */ }
}
