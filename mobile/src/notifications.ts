/** Notifications are only requested when the user taps "Enable notifications". */
import { Audio } from "expo-av";
import Constants from "expo-constants";
import * as Device from "expo-device";
import * as Notifications from "expo-notifications";
import { Platform } from "react-native";
import { send } from "./api";

export const CHANNEL = "signals";
export const SOUND = "signal.wav";

Notifications.setNotificationHandler({
  handleNotification: async () => ({ shouldShowAlert: true, shouldPlaySound: true, shouldSetBadge: false }),
});

async function ensureChannel() {
  if (Platform.OS !== "android") return;
  await Notifications.setNotificationChannelAsync(CHANNEL, {
    name: "Trading signals", importance: Notifications.AndroidImportance.MAX, sound: SOUND,
    vibrationPattern: [0, 110, 70, 220], lightColor: "#C8EE55", lockscreenVisibility: Notifications.AndroidNotificationVisibility.PUBLIC,
  });
}

/** Permission status without prompting (used on launch). */
export async function notificationsGranted(): Promise<boolean> {
  const { status } = await Notifications.getPermissionsAsync();
  return status === "granted";
}

export async function enableNotifications(): Promise<{ ok: boolean; reason?: string }> {
  await ensureChannel();
  let { status } = await Notifications.getPermissionsAsync();
  if (status !== "granted") status = (await Notifications.requestPermissionsAsync()).status;
  if (status !== "granted") return { ok: false, reason: "Notifications were not allowed. You can turn them on in system settings." };
  if (!Device.isDevice) return { ok: false, reason: "Push notifications need a physical phone (simulators can't receive them)." };
  const projectId = (Constants.expoConfig?.extra as any)?.eas?.projectId || (Constants as any).easConfig?.projectId;
  if (!projectId) return { ok: false, reason: "Add your EAS projectId to app.json (run `eas init`) to receive push notifications." };
  const token = (await Notifications.getExpoPushTokenAsync({ projectId })).data;
  await send("/api/push/register", "POST", { token, platform: Platform.OS });
  return { ok: true };
}

let sound: Audio.Sound | null = null;
/** Plays the signature sound in-app (preview and foreground signals). */
export async function playSignal() {
  try {
    if (!sound) sound = (await Audio.Sound.createAsync(require("../assets/sounds/signal.wav"))).sound;
    await sound.setPositionAsync(0);
    await sound.playAsync();
  } catch { /* audio unavailable */ }
}
