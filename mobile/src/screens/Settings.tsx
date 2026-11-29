import { useEffect, useState } from "react";
import { Image, ScrollView, TextInput, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { send } from "../api";
import { Card, Press, T } from "../components/ui";
import { STEPS } from "../learn";
import { playSignal } from "../notifications";
import { font, useTheme } from "../theme";
import type { Me } from "../types";

export function Settings({ me, notificationsOn, onEnable, onSignOut, equity, riskLevel, onSaved }: {
  me: Me; notificationsOn: boolean; onEnable: () => void; onSignOut: () => void; equity?: number; riskLevel?: string; onSaved: () => void;
}) {
  const t = useTheme();
  const [cap, setCap] = useState(String(equity ?? me.equity));
  const [saved, setSaved] = useState(false);
  useEffect(() => { if (equity) setCap(String(equity)); }, [equity]);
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
        <T size={13} color={t.body} style={{ marginTop: 4 }}>{notificationsOn ? "On. New orders, fills, stop moves and exits arrive with the KorouX chime." : "Off. KorouX only asks for permission when you tap the button below."}</T>
        <View style={{ flexDirection: "row", gap: 8, marginTop: 12 }}>
          {!notificationsOn && <Press onPress={onEnable} style={{ flex: 1, backgroundColor: "#121319", borderRadius: 999, paddingVertical: 12, alignItems: "center" }}><T w="black" color="#fff">Enable notifications</T></Press>}
          <Press onPress={playSignal} style={{ flex: notificationsOn ? 1 : 0, backgroundColor: t.soft, borderRadius: 999, paddingVertical: 12, paddingHorizontal: 16, alignItems: "center" }}><T w="bold" color={t.ink}>▶ Play sound</T></Press>
        </View>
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
      <Card style={{ padding: 18, gap: 10 }}>
        <T w="black" size={16}>How KorouX trades</T>
        {STEPS.map(([title, text], i) => (
          <View key={title} style={{ flexDirection: "row", gap: 10 }}>
            <View style={{ width: 24, height: 24, borderRadius: 12, backgroundColor: "#121319", alignItems: "center", justifyContent: "center" }}><T w="black" size={11} color={t.lime}>{i + 1}</T></View>
            <View style={{ flex: 1 }}><T w="black" size={14}>{title}</T><T size={13} color={t.body}>{text}</T></View>
          </View>
        ))}
      </Card>
      <Press onPress={onSignOut} style={{ backgroundColor: t.lossSoft, borderRadius: 999, paddingVertical: 14, alignItems: "center" }}><T w="black" color={t.loss}>Sign out</T></Press>
      <T size={11} color={t.muted} style={{ textAlign: "center", lineHeight: 16 }}>Signals from a systematic trend-following model for research and paper trading. Futures carry a high risk of loss; you place and manage every order yourself.</T>
    </ScrollView>
  );
}
