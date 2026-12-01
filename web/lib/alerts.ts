import { PRODUCT } from "./config";

const KEY = "kx.alerts";
const SOUNDS = { order: "/sounds/koroux_order.wav", update: "/sounds/koroux_update.wav" } as const;
type Kind = keyof typeof SOUNDS;
const players: Partial<Record<Kind, HTMLAudioElement>> = {};

/** New orders and tests use the order sound; stop moves the softer update sound. */
export const soundFor = (type?: string): Kind => (type === "STOP_MOVE" || type === "CLOSED" ? "update" : "order");

const player = (k: Kind) => (players[k] = players[k] || new Audio(SOUNDS[k]));

export const alertsEnabled = () => {
  try { return localStorage.getItem(KEY) === "1"; } catch { return false; }
};

/** Called from a click: asks for browser notification permission and unlocks audio playback. */
export async function enableAlerts(): Promise<boolean> {
  try { const a = player("order"); a.volume = 0.9; await a.play(); } catch { /* autoplay blocked until gesture */ }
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

export function playSound(kind: Kind = "order") {
  const a = player(kind);
  a.currentTime = 0;
  a.play().catch(() => undefined);
}

/** Only signals you act on alert: new orders, stop moves and test alerts. Fills and closes stay in the feed. */
export const ACTIONABLE = new Set(["ORDER", "STOP_MOVE", "TEST"]);

export function notify(title: string, body: string, type?: string) {
  if (!alertsEnabled() || (type && !ACTIONABLE.has(type))) return;
  playSound(soundFor(type));
  if ("Notification" in window && Notification.permission === "granted") {
    try { new Notification(title, { body, tag: `${PRODUCT}-${Date.now()}`, icon: "/icon-192.png" }); } catch { /* ignore */ }
  }
}
