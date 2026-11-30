import { ScrollView, View } from "react-native";
import { SignalCard } from "../components/Items";
import { Card, Press, T } from "../components/ui";
import { send } from "../api";
import { useTheme } from "../theme";
import type { useLive } from "../useLive";

export function Signals({ d, notificationsOn, onEnable }: { d: ReturnType<typeof useLive>; notificationsOn: boolean; onEnable: () => void }) {
  const t = useTheme();
  return (
    <ScrollView contentContainerStyle={{ padding: 16, gap: 10, paddingBottom: 120 }}>
      {!notificationsOn && (
        <Card style={{ padding: 16, backgroundColor: "#121319", borderColor: "#121319" }}>
          <T w="black" size={16} color="#fff">Get signals on your phone</T>
          <T size={13} color="rgba(255,255,255,0.7)" style={{ marginTop: 4 }}>Turn on live alerts to hear the KorouX chime the moment a new order is ready, even when the app is closed.</T>
          <Press onPress={onEnable} style={{ marginTop: 12, backgroundColor: t.lime, borderRadius: 999, paddingVertical: 12, alignItems: "center" }}>
            <T w="black" color="#121319">Enable notifications</T>
          </Press>
        </Card>
      )}
      <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
        <T w="black" size={20}>Signals</T>
        <Press onPress={() => send("/api/push/test", "POST").catch(() => undefined)} style={{ backgroundColor: t.soft, borderRadius: 999, paddingHorizontal: 14, paddingVertical: 8 }}>
          <T w="bold" size={12} color={t.body}>Send test alert</T>
        </Press>
      </View>
      {d.signals.map((s, i) => <SignalCard key={`${s.id ?? s.ts}-${s.label}-${i}`} s={s} i={i} />)}
      {!d.signals.length && <Card style={{ padding: 24, alignItems: "center" }}><T w="black">No signals yet</T><T size={12} color={t.muted} style={{ marginTop: 4, textAlign: "center" }}>New orders appear within seconds of each 4h close.</T></Card>}
    </ScrollView>
  );
}
