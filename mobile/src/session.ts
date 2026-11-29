/** Session token in the device keychain (Keychain on iOS, Keystore-backed storage on Android). */
import * as SecureStore from "expo-secure-store";

const KEY = "koroux_session";
let token: string | null = null;

export const getToken = () => token;
export async function loadToken(): Promise<string | null> {
  try { token = await SecureStore.getItemAsync(KEY); } catch { token = null; }
  return token;
}
export async function saveToken(t: string) { token = t; try { await SecureStore.setItemAsync(KEY, t); } catch { /* ignore */ } }
export async function clearToken() { token = null; try { await SecureStore.deleteItemAsync(KEY); } catch { /* ignore */ } }
