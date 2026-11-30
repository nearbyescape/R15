import { View } from "react-native";
import Animated, { FadeInDown, FadeInRight } from "react-native-reanimated";
import { NAME } from "../config";
import { ago, clockMs, price, usd } from "../format";
import type { LiveView } from "../signalLive";
import { PriceBar } from "./PriceBar";
import type { Activity, Position, SignalEvent } from "../types";
import { STAGE_KEY } from "../learn";
import { useTheme } from "../theme";
import { LiveDot, Pill, Press, T } from "./ui";

export function ActivityRow({ a }: { a: Activity }) {
  const t = useTheme();
  const live = a.origin === "live";
  return (
    // A plain View: this list changes several times a second with live data, and layout animations on such
    // churn crash Reanimated on Android (the 1.0.4 instant-close).
    <View style={{ paddingVertical: 8, paddingHorizontal: 12, borderRadius: 16, backgroundColor: a.level === "error" ? t.lossSoft : "transparent" }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
        <T size={11} w="semibold" color={t.muted}>{clockMs(a.ts)}</T>
        <Pill label={a.stage} bg={live ? t.soft : a.stage === "cycle.done" ? t.lime : t.soft} color={live ? t.info : a.stage === "cycle.done" ? "#121319" : t.body} style={{ paddingVertical: 2, paddingHorizontal: 8 }} />
        {a.asset ? <T size={11} w="semibold" color={t.body}>{a.asset}</T> : null}
        {a.duration_ms != null ? <T size={11} color={t.muted} style={{ marginLeft: "auto" }}>{`${live ? "feed " : ""}${a.duration_ms.toFixed(a.duration_ms < 10 ? 2 : 0)} ms`}</T> : null}
      </View>
      <T size={13} style={{ marginTop: 3, lineHeight: 18 }}>{a.message}</T>
      {STAGE_KEY[a.stage] && !live ? <T size={11} color={t.muted} style={{ marginTop: 2 }}>{STAGE_KEY[a.stage]}</T> : null}
    </View>
  );
}

const KIND: Record<string, string> = { ORDER: "New order", FILLED: "Filled", STOP_MOVE: "Move stop", CLOSED: "Closed", TEST: "Test" };
/** One signal with its live state: note, P&L or distance to fill, and the stop/entry/now bar. Tap for the full card. */
export function SignalCard({ s, v, i, onPress }: { s: SignalEvent; v: LiveView; i: number; onPress: () => void }) {
  const t = useTheme();
  const long = (s.side ?? "").startsWith("L");
  const bg = s.type === "ORDER" ? t.lime : s.type === "CLOSED" ? "#121319" : s.type === "FILLED" ? t.gainSoft : t.soft;
  const fg = s.type === "ORDER" ? "#121319" : s.type === "CLOSED" ? "#fff" : s.type === "FILLED" ? t.gain : t.ink;
  const tone = { gain: t.gain, loss: t.loss, muted: t.muted, ink: t.ink }[v.tone];
  return (
    <Animated.View entering={FadeInRight.delay(Math.min(i, 6) * 40).springify().damping(17)}>
      <Press onPress={onPress} style={{ borderWidth: 1, borderColor: v.kind === "order" ? t.limeDeep : t.line, borderRadius: 20, padding: 14,
        backgroundColor: t.card, opacity: v.kind === "gone" ? 0.7 : 1 }}>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
          <Pill label={KIND[s.type] ?? s.type} bg={bg} color={fg} />
          {s.side ? <T w="black" size={12} color={long ? t.gain : t.loss}>{s.side}</T> : null}
          <T w="bold" size={11} color={t.muted}>{`${s.asset}${s.sleeve ? ` · ${s.sleeve}-bar` : ""}`}</T>
          <T size={11} color={t.muted} style={{ marginLeft: "auto" }}>{ago(s.ts / 1000)}</T>
        </View>
        <T w="black" size={15} style={{ marginTop: 8 }}>{s.title}</T>
        {v.note ? <View style={{ flexDirection: "row", alignItems: "center", gap: 6, marginTop: 3 }}>
          {(v.kind === "open" || v.kind === "order") && <LiveDot color={tone} />}
          <T w="black" size={12.5} color={tone} style={{ flex: 1 }}>{v.note + (v.kind === "open" && v.pnl != null ? ` · ${v.pnl >= 0 ? "+" : ""}${v.pnl.toFixed(2)} USDT` : "")}</T>
        </View> : null}
        <PriceBar v={v} asset={s.asset} />
        <View style={{ flexDirection: "row", alignItems: "flex-end", gap: 8, marginTop: 8 }}>
          <T size={12} color={t.muted} style={{ flex: 1 }}>{s.body}</T>
          <T w="black" size={16} color={t.muted}>›</T>
        </View>
      </Press>
    </Animated.View>
  );
}

export function PositionCard({ p, i }: { p: Position; i: number }) {
  const t = useTheme();
  return (
    <Animated.View entering={FadeInDown.delay(i * 40).springify().damping(18)}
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
