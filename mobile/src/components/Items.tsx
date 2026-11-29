import { View } from "react-native";
import Animated, { FadeInDown, FadeInRight, LinearTransition } from "react-native-reanimated";
import { NAME } from "../config";
import { clockMs, price, usd } from "../format";
import type { Activity, Position, SignalEvent } from "../types";
import { STAGE_KEY } from "../learn";
import { useTheme } from "../theme";
import { Pill, T } from "./ui";

export function ActivityRow({ a }: { a: Activity }) {
  const t = useTheme();
  const live = a.origin === "live";
  return (
    <Animated.View entering={FadeInDown.springify().damping(18)} layout={LinearTransition} style={{ paddingVertical: 8, paddingHorizontal: 12, borderRadius: 16, backgroundColor: a.level === "error" ? t.lossSoft : "transparent" }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
        <T size={11} w="semibold" color={t.muted}>{clockMs(a.ts)}</T>
        <Pill label={a.stage} bg={live ? t.soft : a.stage === "cycle.done" ? t.lime : t.soft} color={live ? t.info : a.stage === "cycle.done" ? "#121319" : t.body} style={{ paddingVertical: 2, paddingHorizontal: 8 }} />
        {a.asset ? <T size={11} w="semibold" color={t.body}>{a.asset}</T> : null}
        {a.duration_ms != null ? <T size={11} color={t.muted} style={{ marginLeft: "auto" }}>{`${live ? "feed " : ""}${a.duration_ms.toFixed(a.duration_ms < 10 ? 2 : 0)} ms`}</T> : null}
      </View>
      <T size={13} style={{ marginTop: 3, lineHeight: 18 }}>{a.message}</T>
      {STAGE_KEY[a.stage] && !live ? <T size={11} color={t.muted} style={{ marginTop: 2 }}>{STAGE_KEY[a.stage]}</T> : null}
    </Animated.View>
  );
}

const KIND: Record<string, string> = { ORDER: "New order", FILLED: "Filled", STOP_MOVE: "Move stop", CLOSED: "Closed", TEST: "Test" };
export function SignalCard({ s, i }: { s: SignalEvent; i: number }) {
  const t = useTheme();
  const long = (s.side ?? "").startsWith("L");
  const bg = s.type === "ORDER" ? t.lime : s.type === "CLOSED" ? "#121319" : s.type === "FILLED" ? t.gainSoft : t.soft;
  const fg = s.type === "ORDER" ? "#121319" : s.type === "CLOSED" ? "#fff" : s.type === "FILLED" ? t.gain : t.ink;
  return (
    <Animated.View entering={FadeInRight.delay(Math.min(i, 6) * 40).springify().damping(17)} layout={LinearTransition}
      style={{ borderWidth: 1, borderColor: t.line, borderRadius: 20, padding: 14, backgroundColor: t.card }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Pill label={KIND[s.type] ?? s.type} bg={bg} color={fg} />
        {s.side ? <T w="black" size={12} color={long ? t.gain : t.loss}>{s.side}</T> : null}
        <T size={11} color={t.muted} style={{ marginLeft: "auto" }}>{clockMs(s.ts)}</T>
      </View>
      <T w="black" size={15} style={{ marginTop: 8 }}>{s.title}</T>
      <T size={13} color={t.body} style={{ marginTop: 2 }}>{s.body}</T>
    </Animated.View>
  );
}

export function PositionCard({ p, i }: { p: Position; i: number }) {
  const t = useTheme();
  return (
    <Animated.View entering={FadeInDown.delay(i * 40).springify().damping(18)} layout={LinearTransition}
      style={{ paddingVertical: 14, paddingHorizontal: 16, borderBottomWidth: 1, borderBottomColor: t.line }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <T w="black" size={15}>{NAME[p.asset]}</T>
        <Pill label={p.side} bg={p.side === "LONG" ? t.gainSoft : t.lossSoft} color={p.side === "LONG" ? t.gain : t.loss} />
        <T size={12} color={t.muted}>{p.sleeve}-bar</T>
        <T w="black" size={15} color={p.r >= 0 ? t.gain : t.loss} style={{ marginLeft: "auto" }}>{`${p.r >= 0 ? "+" : ""}${p.r.toFixed(2)}R`}</T>
      </View>
      <View style={{ flexDirection: "row", marginTop: 8 }}>
        {[["Entry", price(p.entry, p.asset), t.ink], ["Live", price(p.mark, p.asset), t.ink], ["Stop", price(p.stop, p.asset), t.loss],
          ["P&L", `${p.pnl >= 0 ? "+" : ""}${usd(p.pnl)}`, p.pnl >= 0 ? t.gain : t.loss]].map(([k, v, c]) => (
          <View key={k} style={{ flex: 1 }}><T size={11} color={t.muted}>{k}</T><T w="bold" size={13} color={c}>{v}</T></View>
        ))}
      </View>
    </Animated.View>
  );
}
