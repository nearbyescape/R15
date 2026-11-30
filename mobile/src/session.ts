/** Session token in the device keychain (Keychain on iOS, Keystore-backed storage on Android). */
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const KEY = "koroux_session";
// Web preview has no keychain: keep the token in localStorage there.
const web = Platform.OS === "web" && typeof localStorage !== "undefined";
let token: string | null = null;

export const getToken = () => token;
export async function loadToken(): Promise<string | null> {
  try { token = web ? localStorage.getItem(KEY) : await SecureStore.getItemAsync(KEY); } catch { token = null; }
  return token;
}
export async function saveToken(t: string) {
  token = t;
  try { if (web) localStorage.setItem(KEY, t); else await SecureStore.setItemAsync(KEY, t); } catch { /* ignore */ }
}
export async function clearToken() {
  token = null;
  try { if (web) localStorage.removeItem(KEY); else await SecureStore.deleteItemAsync(KEY); } catch { /* ignore */ }
}
