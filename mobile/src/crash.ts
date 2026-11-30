import Constants from "expo-constants";
import { Platform } from "react-native";
import { API_URL } from "./config";
import { getToken } from "./session";

/** Sends a crash report to the KorouX server (visible to the super admin). Never throws. */
export function reportError(err: unknown, where: string) {
  try {
    const e = err instanceof Error ? err : new Error(String(err));
    const t = getToken();
    fetch(`${API_URL}/api/client-error`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(t ? { Authorization: `Bearer ${t}` } : {}) },
      body: JSON.stringify({ message: `${e.name}: ${e.message}`.slice(0, 1900), stack: String(e.stack ?? "").slice(0, 5000),
        where, platform: `${Platform.OS} ${Platform.Version}`, version: Constants.expoConfig?.version ?? "" }),
    }).catch(() => undefined);
  } catch { /* reporting must never crash the app */ }
}

/** Fatal JS errors would otherwise close the app or leave a blank screen: report them and show them instead. */
export function installGlobalHandler(onFatal: (e: Error) => void) {
  const g = globalThis as any;
  const EU = g.ErrorUtils;
  if (!EU?.setGlobalHandler) return;
  const prev = EU.getGlobalHandler?.();
  EU.setGlobalHandler((e: Error, isFatal?: boolean) => {
    reportError(e, isFatal ? "global (fatal)" : "global");
    if (isFatal) onFatal(e); else prev?.(e, isFatal);
  });
}
