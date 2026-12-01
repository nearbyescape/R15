import { Manrope_500Medium, Manrope_600SemiBold, Manrope_700Bold, Manrope_800ExtraBold, useFonts } from "@expo-google-fonts/manrope";
import { StatusBar } from "expo-status-bar";
import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Alert, AppState, BackHandler, Image, Linking, Platform, Pressable, Text, View, useColorScheme } from "react-native";
import Animated, { FadeIn, FadeInUp, FadeOutUp, useAnimatedStyle, withSpring } from "react-native-reanimated";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { AuthRequired, get, send, setOnAuthLost } from "./src/api";
import { LiveDot, T } from "./src/components/ui";
import { CrashScreen, ErrorBoundary } from "./src/components/ErrorBoundary";
import { installGlobalHandler, reportPreviousNativeCrash } from "./src/crash";
import { askBatteryExemption, batteryExempt, enableNotifications, notificationsOn, resumeLiveAlerts, setAppVisible,
  stopLiveAlerts } from "./src/notifications";
import { ChartScreen } from "./src/screens/ChartScreen";
import { Home } from "./src/screens/Home";
import { Login } from "./src/screens/Login";
import { Positions } from "./src/screens/Positions";
import { Settings } from "./src/screens/Settings";
import { Signals } from "./src/screens/Signals";
import { clearToken, loadToken } from "./src/session";
import { useTheme } from "./src/theme";
import type { Me, SignalEvent } from "./src/types";
import { useLive } from "./src/useLive";

const TABS = [["home", "Home"], ["chart", "Chart"], ["signals", "Signals"], ["positions", "Positions"], ["settings", "You"]] as const;
type Tab = (typeof TABS)[number][0];

/** Shown while starting: never a blank screen. Uses system fonts (the app fonts may still be loading). */
function Boot({ dark, status, onRetry }: { dark: boolean; status: string; onRetry?: () => void }) {
  const fg = dark ? "#fff" : "#121319";
  return (
    <View style={{ flex: 1, backgroundColor: dark ? "#0C0D11" : "#F6F7F4", alignItems: "center", justifyContent: "center", padding: 32 }}>
      <Image source={require("./assets/logo-black.png")} style={{ width: 200, height: 40, tintColor: fg }} resizeMode="contain" />
      {onRetry ? null : <ActivityIndicator color={dark ? "#C8EE55" : "#121319"} style={{ marginTop: 28 }} />}
      <Text style={{ color: dark ? "rgba(255,255,255,0.7)" : "#494B57", marginTop: 14, fontSize: 14, textAlign: "center", lineHeight: 20 }}>{status}</Text>
      {onRetry ? (
        <Pressable onPress={onRetry} style={{ marginTop: 18, backgroundColor: "#C8EE55", borderRadius: 999, paddingVertical: 12, paddingHorizontal: 28 }}>
          <Text style={{ color: "#121319", fontWeight: "800", fontSize: 15 }}>Try again</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

export default function App() {
  // Android: Manrope is built into the APK (expo-font plugin), nothing to load. The web preview loads it.
  const [fontsLoaded, fontError] = Platform.OS === "web"
    ? useFonts({ Manrope_500Medium, Manrope_600SemiBold, Manrope_700Bold, Manrope_800ExtraBold })   // eslint-disable-line react-hooks/rules-of-hooks
    : [true, null];
  const [fontWait, setFontWait] = useState(true);
  const [me, setMe] = useState<Me | null | undefined>(undefined);       // undefined = checking
  const [bootError, setBootError] = useState("");
  const [fatal, setFatal] = useState<Error | null>(null);
  const check = useCallback(async () => {
    setBootError("");
    if (!(await loadToken())) { setMe(null); return; }
    try { setMe(await get<Me>("/api/auth/me", 12000)); }
    catch (e) {
      if (e instanceof AuthRequired) setMe(null);                         // session ended: sign in again
      else { setMe(undefined); setBootError((e as Error).message || "Can't reach the KorouX server."); }
    }
  }, []);
  useEffect(() => {
    installGlobalHandler(setFatal);
    reportPreviousNativeCrash();
    setOnAuthLost(() => { clearToken(); setMe(null); });
    check();
    const t = setTimeout(() => setFontWait(false), 4000);              // fonts slow? carry on with system fonts
    return () => clearTimeout(t);
  }, [check]);
  const t = useTheme();
  const scheme = useColorScheme();
  const signOut = async () => { stopLiveAlerts(); await send("/api/auth/logout", "POST").catch(() => undefined); await clearToken(); setMe(null); };
  if (fatal) return <CrashScreen error={fatal} onRetry={() => { setFatal(null); check(); }} onSignOut={signOut} />;
  if (bootError) return <Boot dark={scheme === "dark"} status={`Can't reach KorouX: ${bootError}`} onRetry={check} />;
  // Android: fonts are built into the APK, so only the web preview waits for them.
  if ((Platform.OS === "web" && !fontsLoaded && !fontError && fontWait) || me === undefined) {
    return <Boot dark={scheme === "dark"} status="Connecting to KorouX…" />;
  }
  return (
    <ErrorBoundary where="App" onSignOut={signOut}>
      <SafeAreaProvider>
        <StatusBar style={scheme === "dark" ? "light" : "dark"} />
        <SafeAreaView style={{ flex: 1, backgroundColor: t.canvas }} edges={["top"]}>
          {me ? <ErrorBoundary where="Main" onSignOut={signOut}><Main me={me} onSignOut={signOut} /></ErrorBoundary>
            : <ErrorBoundary where="Login"><Login onSignedIn={check} /></ErrorBoundary>}
        </SafeAreaView>
      </SafeAreaProvider>
    </ErrorBoundary>
  );
}

function Main({ me, onSignOut }: { me: Me; onSignOut: () => void }) {
  const t = useTheme();
  const [tab, setTab] = useState<Tab>("home");
  const [asset, setAsset] = useState("BTC");
  const [toast, setToast] = useState<SignalEvent | null>(null);
  const [notif, setNotif] = useState(false);
  const d = useLive((e) => { setToast(e); setTimeout(() => setToast(null), 4500); });
  const [battery, setBattery] = useState(true);
  useEffect(() => {
    resumeLiveAlerts().then(() => notificationsOn()).then(setNotif).catch(() => undefined);
    setBattery(batteryExempt());
    // The live service stays quiet while the app is open (the app plays the sound itself).
    // The flag expires after 90 s on the native side, so this heartbeat keeps it fresh while the app is open.
    setAppVisible(AppState.currentState === "active");
    const beat = setInterval(() => setAppVisible(AppState.currentState === "active"), 30_000);
    const app = AppState.addEventListener("change", (st) => {
      setAppVisible(st === "active");
      if (st === "active") { setBattery(batteryExempt()); resumeLiveAlerts().then(() => notificationsOn()).then(setNotif).catch(() => undefined); }
    });
    // Tapping a KorouX notification opens koroux://signals.
    const open = (url?: string | null) => { if (url && url.includes("signals")) setTab("signals"); };
    Linking.getInitialURL().then(open).catch(() => undefined);
    const link = Linking.addEventListener("url", (e) => open(e.url));
    return () => { clearInterval(beat); app.remove(); link.remove(); };
  }, []);
  // Android back button: return to Home first, then let the system handle it.
  useEffect(() => {
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      if (tab !== "home") { setTab("home"); return true; }
      return false;
    });
    return () => sub.remove();
  }, [tab]);
  const enable = async () => {
    const r: { ok: boolean; reason?: string; battery?: boolean } = await enableNotifications().catch((e) => ({ ok: false, reason: String(e) }));
    if (!r.ok) { Alert.alert("Notifications", r.reason ?? "Could not enable notifications."); return; }
    setNotif(true);
    if (!r.battery) {
      Alert.alert("Allow alerts while the phone sleeps",
        "Android may pause KorouX in the background to save battery, which can delay alerts. Allow KorouX to run unrestricted so signals arrive instantly.",
        [{ text: "Not now", style: "cancel" }, { text: "Allow", onPress: () => askBatteryExemption() }]);
    }
  };
  const idx = TABS.findIndex(([k]) => k === tab);
  const [barW, setBarW] = useState(0);
  const ind = useAnimatedStyle(() => ({ transform: [{ translateX: withSpring((barW / TABS.length) * idx, { damping: 18, stiffness: 220 }) }] }));
  return (
    <View style={{ flex: 1 }}>
      <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: 16, paddingVertical: 8 }}>
        <Image source={require("./assets/logo-black.png")} style={{ width: 132, height: 26, tintColor: t.ink }} resizeMode="contain" />
        <View style={{ flexDirection: "row", alignItems: "center", gap: 6, backgroundColor: t.soft, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 6 }}>
          <LiveDot color={d.feed === "live" ? t.gain : t.loss} />
          <T w="bold" size={11}>{d.feed === "live" ? `LIVE · ${d.stats.latency} ms` : d.feed.toUpperCase()}</T>
        </View>
      </View>
      <Animated.View key={tab} entering={FadeIn.duration(220)} style={{ flex: 1 }}>
        {tab === "home" && <Home d={d} onOpenChart={(a) => { setAsset(a); setTab("chart"); }} />}
        {tab === "chart" && <ChartScreen d={d} asset={asset} setAsset={setAsset} />}
        {tab === "signals" && <Signals d={d} notificationsOn={notif} onEnable={enable} onChart={(a) => { setAsset(a); setTab("chart"); }} />}
        {tab === "positions" && <Positions d={d} />}
        {tab === "settings" && <Settings me={me} notificationsOn={notif} onEnable={enable} onSignOut={onSignOut}
          batteryOk={battery} onBattery={askBatteryExemption}
          equity={d.overview?.settings?.equity} riskLevel={d.overview?.settings?.risk_level} onSaved={d.reload}
          book={{ positions: d.positions.length, orders: d.orders.length, since: d.overview?.paper_start }} />}
      </Animated.View>
      {toast && (
        <Animated.View entering={FadeInUp.springify().damping(15)} exiting={FadeOutUp} style={{ position: "absolute", top: 50, left: 16, right: 16, backgroundColor: "#121319", borderRadius: 20, padding: 14, shadowColor: "#000", shadowOpacity: 0.25, shadowRadius: 20, elevation: 8 }}>
          <Pressable onPress={() => { setTab("signals"); setToast(null); }}>
            <T w="black" size={11} color={t.lime}>NEW SIGNAL</T>
            <T w="black" size={15} color="#fff" style={{ marginTop: 2 }}>{toast.title}</T>
            <T size={12} color="rgba(255,255,255,0.75)">{toast.body}</T>
          </Pressable>
        </Animated.View>
      )}
      <View style={{ position: "absolute", bottom: 22, left: 16, right: 16, backgroundColor: "#121319", borderRadius: 999, padding: 6, flexDirection: "row" }}
        onLayout={(e) => setBarW(e.nativeEvent.layout.width - 12)}>
        <Animated.View style={[{ position: "absolute", top: 6, bottom: 6, left: 6, width: barW / TABS.length, borderRadius: 999, backgroundColor: t.lime }, ind]} />
        {TABS.map(([k, label]) => (
          <Pressable key={k} onPress={() => setTab(k)} style={{ flex: 1, paddingVertical: 11, alignItems: "center" }} accessibilityRole="tab" accessibilityState={{ selected: tab === k }}>
            <T w="black" size={12} color={tab === k ? "#121319" : "rgba(255,255,255,0.75)"}>{label}</T>
          </Pressable>
        ))}
      </View>
    </View>
  );
}
