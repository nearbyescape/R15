import { useMemo, useState } from "react";
import { ScrollView, View } from "react-native";
import Animated, { useAnimatedStyle, withSpring } from "react-native-reanimated";
import { SignalCard } from "../components/Items";
import { NextSignals } from "../components/NextSignals";
import { SignalSheet } from "../components/SignalSheet";
import { Card, Press, T } from "../components/ui";
import { send } from "../api";
import { liveView } from "../signalLive";
import { useTheme } from "../theme";
import type { SignalEvent } from "../types";
import type { useLive } from "../useLive";

const TABS = [["all", "All"], ["action", "To act on"], ["open", "Open"], ["closed", "Closed"]] as const;
type Tab = (typeof TABS)[number][0];

export function Signals({ d, notificationsOn, onEnable, onChart }: {
  d: ReturnType<typeof useLive>; notificationsOn: boolean; onEnable: () => void; onChart: (asset: string) => void;
}) {
  const t = useTheme();
  const [tab, setTab] = useState<Tab>("all");
  const [open, setOpen] = useState<SignalEvent | null>(null);
  const rows = useMemo(() => d.signals.map((s) => ({ s, v: liveView(s, d.positions, d.orders, d.ticks[s.asset]?.price) })), [d.signals, d.positions, d.orders, d.ticks]);
  const act = (r: (typeof rows)[number]) => r.v.kind === "order" || (r.s.type === "STOP_MOVE" && r.v.kind === "open");
  let shown = rows.filter((r) => tab === "all" || (tab === "action" ? act(r) : tab === "open" ? r.v.kind === "open" && r.s.type !== "STOP_MOVE" : r.s.type === "CLOSED"));
  if (tab === "open") shown = shown.filter((r, i) => shown.findIndex((x) => x.s.label === r.s.label) === i);
  const nAct = rows.filter(act).length;
  const i = TABS.findIndex(([k]) => k === tab);
  const ind = useAnimatedStyle(() => ({ transform: [{ translateX: withSpring(i * 84, { damping: 18, stiffness: 220 }) }] }));
  return (
    <>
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
          <View>
            <T w="black" size={20}>Signals</T>
            <T size={12} color={t.muted}>{`${d.positions.length} open · ${d.orders.length} pending · tap for details`}</T>
          </View>
          <Press onPress={() => send("/api/push/test", "POST").catch(() => undefined)} style={{ backgroundColor: t.soft, borderRadius: 999, paddingHorizontal: 14, paddingVertical: 8 }}>
            <T w="bold" size={12} color={t.body}>Send test alert</T>
          </Press>
        </View>
        <NextSignals charts={d.charts} ticks={d.ticks} />
        <View style={{ flexDirection: "row", backgroundColor: t.soft, borderRadius: 999, padding: 4, alignSelf: "flex-start" }}>
          <Animated.View style={[{ position: "absolute", top: 4, left: 4, width: 84, bottom: 4, borderRadius: 999, backgroundColor: "#121319" }, ind]} />
          {TABS.map(([k, l]) => (
            <Press key={k} onPress={() => setTab(k)} style={{ width: 84, paddingVertical: 8, alignItems: "center" }}>
              <T w="black" size={12} color={tab === k ? "#fff" : t.body}>{k === "action" && nAct ? `${l} · ${nAct}` : l}</T>
            </Press>
          ))}
        </View>
        {shown.map((r, k) => <SignalCard key={`${r.s.id ?? r.s.ts}-${r.s.label}`} s={r.s} v={r.v} i={k} onPress={() => setOpen(r.s)} />)}
        {!shown.length && <Card style={{ padding: 24, alignItems: "center" }}>
          <T w="black">{tab === "all" ? "No signals yet" : "Nothing here right now"}</T>
          <T size={12} color={t.muted} style={{ marginTop: 4, textAlign: "center" }}>New orders appear within seconds of a 4h close. The bars above show how close each market is.</T>
        </Card>}
      </ScrollView>
      <SignalSheet s={open} positions={d.positions} orders={d.orders} ticks={d.ticks} onClose={() => setOpen(null)} onChart={onChart} />
    </>
  );
}
