import { useEffect, useState } from "react";
import { Alert, Image, Linking, ScrollView, TextInput, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { send } from "../api";
import { Card, Press, T } from "../components/ui";
import { STEPS } from "../learn";
import { API_URL } from "../config";
import { alertStatus, openAlertSettings, playSound } from "../notifications";
import type { LiveStatus } from "../../modules/koroux-live";
import { font, useTheme } from "../theme";
import type { Me } from "../types";

export function Settings({ me, notificationsOn, onEnable, onSignOut, equity, riskLevel, onSaved, batteryOk, onBattery, book }: {
  me: Me; notificationsOn: boolean; onEnable: () => void; onSignOut: () => void; equity?: number; riskLevel?: string; onSaved: () => void;
  batteryOk: boolean; onBattery: () => void; book?: { positions: number; orders: number; since?: number };
}) {
  const t = useTheme();
  const [cap, setCap] = useState(String(equity ?? me.equity));
  const [saved, setSaved] = useState(false);
  useEffect(() => { if (equity) setCap(String(equity)); }, [equity]);
  const [resetMsg, setResetMsg] = useState("");
  const [link, setLink] = useState<LiveStatus | null>(null);
  useEffect(() => { const read = () => setLink(alertStatus()); read(); const i = setInterval(read, 10_000); return () => clearInterval(i); }, []);
  const ago = (ms: number) => {
    if (!ms) return "never";
    const s = Math.max(0, (Date.now() - ms) / 1000);
    return s < 90 ? "just now" : s < 5400 ? `${Math.round(s / 60)} min ago` : s < 172800 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} days ago`;
  };
  const healthy = !!link && link.running && Date.now() - link.lastMessage < 20 * 60_000;
  const freshStart = () => Alert.alert("Fresh start?",
    `This removes all ${book?.positions ?? 0} open trades and ${book?.orders ?? 0} pending orders, clears the signal feed and restarts the paper account from the latest 4h bar. Your exchange positions are not touched.`,
    [{ text: "Cancel", style: "cancel" }, { text: "Fresh start", style: "destructive", onPress: async () => {
      setResetMsg("Starting fresh…");
      try {
        const r = await send<{ closed_positions: number; cancelled_orders: number; new_orders: number }>("/api/admin/fresh-start", "POST", { confirm: "FRESH START" });
        setResetMsg(`Done: ${r.closed_positions} trades and ${r.cancelled_orders} orders removed.${r.new_orders ? ` ${r.new_orders} new order(s) from the latest bar.` : " Waiting for the next breakout."}`);
        onSaved();
      } catch (e) { setResetMsg((e as Error).message); }
    } }]);
  const save = async () => { await send("/api/settings", "PUT", { equity: Number(cap) }); setSaved(true); onSaved(); setTimeout(() => setSaved(false), 1500); };
  return (
    <ScrollView contentContainerStyle={{ padding: 16, gap: 12, paddingBottom: 120 }}>
      <Animated.View entering={FadeInDown.springify().damping(18)}>
        <Card style={{ padding: 18, alignItems: "center" }}>
          <Image source={require("../../assets/logo-black.png")} style={{ width: 180, height: 36, tintColor: t.ink }} resizeMode="contain" />
          <T color={t.body} style={{ marginTop: 10 }}>{`Signed in as `}<T w="black">{me.username}</T>{me.role === "super_admin" ? " · super admin" : ""}</T>
        </Card>
      </Animated.View>
      <Card style={{ padding: 18 }}>
        <T w="black" size={16}>Notifications</T>
        <T size={13} color={t.body} style={{ marginTop: 4 }}>{notificationsOn
          ? "On. KorouX keeps a private connection to your server (no Google services) and alerts you the moment a signal fires."
          : "Off. KorouX only asks for permission when you tap the button below."}</T>
        {link && (link.enabled || link.paused) && (
          <View style={{ marginTop: 10, borderRadius: 16, padding: 12, backgroundColor: link.paused ? t.lossSoft : healthy ? t.gainSoft : t.soft }}>
            <T w="black" size={13} color={link.paused ? t.loss : healthy ? t.gain : t.ink}>
              {link.paused ? "Alerts paused: your session ended" : healthy ? "● Alert link connected" : "○ Alert link not connected right now"}</T>
            <T size={12} color={t.body} style={{ marginTop: 2 }}>
              {link.paused ? "They resume by themselves now that you're signed in." :
                `Last contact with your server ${ago(link.lastMessage)} · last alert ${ago(link.lastAlert)}`}</T>
            {!link.paused && !healthy && <T size={11} color={t.muted} style={{ marginTop: 4 }}>If this stays for more than 15 minutes, allow KorouX to run unrestricted (battery) and check your phone's autostart setting.</T>}
          </View>
        )}
        {notificationsOn && !batteryOk && (
          <Press onPress={onBattery} style={{ marginTop: 10, backgroundColor: t.lossSoft, borderRadius: 16, padding: 12 }}>
            <T w="black" size={13} color={t.loss}>Battery optimisation can delay alerts</T>
            <T size={12} color={t.body}>Tap to let KorouX run unrestricted, so signals arrive instantly while the phone sleeps.</T>
          </Press>
        )}
        {!notificationsOn && (
          <Press onPress={onEnable} style={{ marginTop: 12, backgroundColor: "#121319", borderRadius: 999, paddingVertical: 13, alignItems: "center" }}>
            <T w="black" color="#fff">Enable notifications</T>
          </Press>
        )}
        <T size={12} w="bold" color={t.muted} style={{ marginTop: 14 }}>KOROUX SOUNDS</T>
        <View style={{ flexDirection: "row", gap: 8, marginTop: 6 }}>
          <Press onPress={() => playSound("order")} style={{ flex: 1, backgroundColor: t.soft, borderRadius: 16, padding: 12 }}>
            <T w="black" size={13}>▶ New order</T><T size={11} color={t.muted}>Rising three-note chime</T>
          </Press>
          <Press onPress={() => playSound("update")} style={{ flex: 1, backgroundColor: t.soft, borderRadius: 16, padding: 12 }}>
            <T w="black" size={13}>▶ Trade update</T><T size={11} color={t.muted}>Soft stop-move / close tone</T>
          </Press>
        </View>
        <T size={11} color={t.muted} style={{ marginTop: 8 }}>Sounds play on your notification volume. Silent or Do Not Disturb mode mutes them.</T>
        <Press onPress={openAlertSettings} style={{ marginTop: 8, borderWidth: 1, borderColor: t.line, borderRadius: 999, paddingVertical: 10, alignItems: "center" }}>
          <T w="bold" size={13}>Sound & alert settings ›</T>
        </Press>
      </Card>
      <Card style={{ padding: 18 }}>
        <T w="black" size={16}>Your trading capital</T>
        <T size={13} color={t.body} style={{ marginTop: 4 }}>{`Every order size is scaled to this amount. Risk level: ${riskLevel ?? "standard"} (set by the super admin).`}</T>
        <TextInput value={cap} onChangeText={(v) => setCap(v.replace(/[^0-9.]/g, ""))} keyboardType="decimal-pad"
          style={{ marginTop: 10, backgroundColor: t.soft, borderRadius: 16, paddingHorizontal: 16, paddingVertical: 12, fontFamily: font.black, fontSize: 18, color: t.ink }} />
        <Press onPress={save} style={{ marginTop: 10, backgroundColor: saved ? t.lime : "#121319", borderRadius: 999, paddingVertical: 12, alignItems: "center" }}>
          <T w="black" color={saved ? "#121319" : "#fff"}>{saved ? "Saved" : "Save capital"}</T>
        </Press>
      </Card>
      {me.role === "super_admin" && (
        <Card style={{ padding: 18, borderColor: t.lossSoft }}>
          <T w="black" size={16}>Fresh start</T>
          <T size={13} color={t.body} style={{ marginTop: 4 }}>{`Clear all ${book?.positions ?? 0} open trades and ${book?.orders ?? 0} orders and restart the paper account now. Trades then open only on new breakouts.`}</T>
          {book?.since ? <T size={11} color={t.muted} style={{ marginTop: 4 }}>{`Paper account since ${new Date(book.since * 1000).toLocaleString()}`}</T> : null}
          <Press onPress={freshStart} style={{ marginTop: 12, backgroundColor: t.loss, borderRadius: 999, paddingVertical: 12, alignItems: "center" }}>
            <T w="black" color="#fff">↺ Fresh start</T>
          </Press>
          {resetMsg ? <T size={12} w="semibold" color={t.body} style={{ marginTop: 8 }}>{resetMsg}</T> : null}
        </Card>
      )}
      <Card style={{ padding: 18, gap: 10 }}>
        <T w="black" size={16}>How KorouX trades</T>
        {STEPS.map(([title, text], i) => (
          <View key={title} style={{ flexDirection: "row", gap: 10 }}>
            <View style={{ width: 24, height: 24, borderRadius: 12, backgroundColor: "#121319", alignItems: "center", justifyContent: "center" }}><T w="black" size={11} color={t.lime}>{i + 1}</T></View>
            <View style={{ flex: 1 }}><T w="black" size={14}>{title}</T><T size={13} color={t.body}>{text}</T></View>
          </View>
        ))}
      </Card>
      <Press onPress={() => Linking.openURL(API_URL)} style={{ backgroundColor: t.card, borderWidth: 1, borderColor: t.line, borderRadius: 999, paddingVertical: 14, alignItems: "center" }}>
        <T w="black">Open the web dashboard ↗</T>
      </Press>
      <Press onPress={onSignOut} style={{ backgroundColor: t.lossSoft, borderRadius: 999, paddingVertical: 14, alignItems: "center" }}><T w="black" color={t.loss}>Sign out</T></Press>
      <T size={11} color={t.muted} style={{ textAlign: "center", lineHeight: 16 }}>Signals from a systematic trend-following model for research and paper trading. Futures carry a high risk of loss; you place and manage every order yourself.</T>
    </ScrollView>
  );
}
