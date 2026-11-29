import { PRODUCT } from "./config";

const KEY = "tp.alerts";
let audio: HTMLAudioElement | null = null;

export const alertsEnabled = () => {
  try { return localStorage.getItem(KEY) === "1"; } catch { return false; }
};

/** Called from a click: asks for browser notification permission and unlocks the signature sound. */
export async function enableAlerts(): Promise<boolean> {
  audio = audio || new Audio("/sounds/signal.wav");
  try { audio.volume = 0.9; await audio.play(); } catch { /* autoplay blocked until gesture */ }
  let ok = true;
  if ("Notification" in window && Notification.permission !== "granted") {
    ok = (await Notification.requestPermission()) === "granted";
  }
  try { localStorage.setItem(KEY, "1"); } catch { /* private mode */ }
  return ok;
}

export function disableAlerts() {
  try { localStorage.setItem(KEY, "0"); } catch { /* ignore */ }
}

export function playSignal() {
  audio = audio || new Audio("/sounds/signal.wav");
  audio.currentTime = 0;
  audio.play().catch(() => undefined);
}

export function notify(title: string, body: string) {
  if (!alertsEnabled()) return;
  playSignal();
  if ("Notification" in window && Notification.permission === "granted") {
    try { new Notification(title, { body, tag: `${PRODUCT}-${Date.now()}`, icon: "/icon-192.png" }); } catch { /* ignore */ }
  }
}
