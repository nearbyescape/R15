import { Manrope_500Medium, Manrope_600SemiBold, Manrope_700Bold, Manrope_800ExtraBold, useFonts } from "@expo-google-fonts/manrope";
import { StatusBar } from "expo-status-bar";
import { useCallback, useEffect, useState } from "react";
import { Alert, AppState, BackHandler, Image, Linking, Pressable, View, useColorScheme } from "react-native";
import Animated, { FadeIn, FadeInUp, FadeOutUp, useAnimatedStyle, withSpring } from "react-native-reanimated";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { get, send, setOnAuthLost } from "./src/api";
import { LiveDot, T } from "./src/components/ui";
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

export default function App() {
  const [fontsLoaded] = useFonts({ Manrope_500Medium, Manrope_600SemiBold, Manrope_700Bold, Manrope_800ExtraBold });
  const [me, setMe] = useState<Me | null | undefined>(undefined);       // undefined = checking
  const check = useCallback(async () => {
    if (!(await loadToken())) { setMe(null); return; }
    try { setMe(await get<Me>("/api/auth/me")); } catch { setMe(null); }
  }, []);
  useEffect(() => { setOnAuthLost(() => { clearToken(); setMe(null); }); check(); }, [check]);
  const t = useTheme();
  const scheme = useColorScheme();
  if (!fontsLoaded || me === undefined) return <View style={{ flex: 1, backgroundColor: t.canvas }} />;
  return (
    <SafeAreaProvider>
      <StatusBar style={scheme === "dark" ? "light" : "dark"} />
      <SafeAreaView style={{ flex: 1, backgroundColor: t.canvas }} edges={["top"]}>
        {me ? <Main me={me} onSignOut={async () => { stopLiveAlerts(); await send("/api/auth/logout", "POST").catch(() => undefined); await clearToken(); setMe(null); }} />
          : <Login onSignedIn={check} />}
      </SafeAreaView>
    </SafeAreaProvider>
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
    setAppVisible(AppState.currentState === "active");
    const app = AppState.addEventListener("change", (st) => { setAppVisible(st === "active"); if (st === "active") setBattery(batteryExempt()); });
    // Tapping a KorouX notification opens koroux://signals.
    const open = (url?: string | null) => { if (url && url.includes("signals")) setTab("signals"); };
    Linking.getInitialURL().then(open).catch(() => undefined);
    const link = Linking.addEventListener("url", (e) => open(e.url));
    return () => { app.remove(); link.remove(); };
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
