import * as Clipboard from "expo-clipboard";
import * as Haptics from "expo-haptics";
import { useState } from "react";
import { Modal, Pressable, ScrollView, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { NAME } from "../config";
import { signalInfo } from "../signalInfo";
import { liveView } from "../signalLive";
import { useTheme } from "../theme";
import type { Order, Position, SignalEvent, Tick } from "../types";
import { PriceBar } from "./PriceBar";
import { Pill, Press, T } from "./ui";

const KIND: Record<string, string> = { ORDER: "New order", FILLED: "Filled", STOP_MOVE: "Move stop", CLOSED: "Closed", TEST: "Test" };

/** The full card for one signal: live status, what to do on Binance, every number (tap to copy) and why. */
export function SignalSheet({ s, positions, orders, ticks, onClose, onChart }: {
  s: SignalEvent | null; positions: Position[]; orders: Order[]; ticks: Record<string, Tick>; onClose: () => void; onChart: (asset: string) => void;
}) {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const [copied, setCopied] = useState("");
  if (!s) return null;
  const info = signalInfo(s, positions, orders);
  const v = liveView(s, positions, orders, ticks[s.asset]?.price);
  const long = s.side === "LONG";
  const tone = { gain: t.gain, loss: t.loss, muted: t.muted, ink: t.ink }[v.tone];
  const copy = (val: string, k: string) => { Clipboard.setStringAsync(val).catch(() => undefined); Haptics.selectionAsync().catch(() => undefined); setCopied(k); setTimeout(() => setCopied(""), 1200); };
  return (
    <Modal visible transparent animationType="slide" onRequestClose={onClose} statusBarTranslucent>
      <Pressable onPress={onClose} style={{ flex: 1, backgroundColor: "rgba(0,0,0,0.45)" }} />
      <View style={{ maxHeight: "90%", backgroundColor: t.card, borderTopLeftRadius: 28, borderTopRightRadius: 28, overflow: "hidden" }}>
        <ScrollView contentContainerStyle={{ paddingBottom: insets.bottom + 20 }}>
          <View style={{ padding: 20, paddingTop: 12, backgroundColor: s.type === "ORDER" ? t.lime : t.soft }}>
            <View style={{ alignSelf: "center", width: 40, height: 5, borderRadius: 3, backgroundColor: "rgba(18,19,25,0.2)", marginBottom: 12 }} />
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Pill label={KIND[s.type] ?? s.type} bg="#121319" color={s.type === "ORDER" ? t.lime : "#fff"} />
              {s.side ? <T w="black" size={12} color={s.type === "ORDER" ? "#121319" : long ? t.gain : t.loss}>{s.side}</T> : null}
              <T w="bold" size={12} color={s.type === "ORDER" ? "#121319" : t.body}>{NAME[s.asset] ?? s.asset}</T>
              <View style={{ flex: 1 }} />
              <Press onPress={onClose} style={{ width: 34, height: 34, borderRadius: 17, backgroundColor: "rgba(255,255,255,0.7)", alignItems: "center", justifyContent: "center" }}>
                <T w="black" size={14} color="#121319">✕</T>
              </Press>
            </View>
            <T w="black" size={22} color={s.type === "ORDER" ? "#121319" : t.ink} style={{ marginTop: 10, lineHeight: 28 }}>{info.headline}</T>
            <T size={12} color={s.type === "ORDER" ? "rgba(18,19,25,0.7)" : t.muted} style={{ marginTop: 4 }}>
              {`${new Date(s.ts).toLocaleString()}${info.status.text ? "  ·  " + info.status.text : ""}`}</T>
          </View>
          <View style={{ padding: 20, gap: 16 }}>
            {v.kind !== "none" && (
              <View style={{ borderWidth: 1, borderColor: t.line, borderRadius: 18, padding: 14 }}>
                <T w="black" size={11} color={t.muted}>{v.kind === "closed" ? "HOW IT ENDED" : "LIVE"}</T>
                <T w="black" size={14} color={tone} style={{ marginTop: 2 }}>
                  {v.note + (v.kind === "open" && v.pnl != null ? ` · ${v.pnl >= 0 ? "+" : ""}${v.pnl.toFixed(2)} USDT` : "")}</T>
                <PriceBar v={v} asset={s.asset} />
              </View>
            )}
            <View style={{ gap: 10 }}>
              <T w="black" size={11} color={t.muted}>WHAT TO DO</T>
              {info.steps.map((st, i) => (
                <Animated.View key={i} entering={FadeInDown.delay(60 + i * 50).springify().damping(18)} style={{ flexDirection: "row", gap: 10 }}>
                  <View style={{ width: 24, height: 24, borderRadius: 12, backgroundColor: "#121319", alignItems: "center", justifyContent: "center" }}>
                    <T w="black" size={11} color={t.lime}>{String(i + 1)}</T>
                  </View>
                  <T size={14} style={{ flex: 1, lineHeight: 20 }}>{st}</T>
                </Animated.View>
              ))}
            </View>
            {!!info.rows.length && (
              <View style={{ flexDirection: "row", flexWrap: "wrap", borderWidth: 1, borderColor: t.line, borderRadius: 18, overflow: "hidden" }}>
                {info.rows.map((r) => (
                  <Pressable key={r.label} disabled={!r.copy} onPress={() => r.copy && copy(r.copy, r.label)}
                    style={{ width: "50%", padding: 12, borderColor: t.line, borderBottomWidth: 1, borderRightWidth: 1 }}>
                    <T w="bold" size={10} color={t.muted}>{r.label.toUpperCase()}</T>
                    <T w="black" size={14} color={r.tone === "gain" ? t.gain : r.tone === "loss" ? t.loss : t.ink}>
                      {r.value}{r.copy ? <T size={11} color={copied === r.label ? t.gain : t.muted}>{copied === r.label ? "  ✓ copied" : "  ⧉"}</T> : null}</T>
                  </Pressable>
                ))}
              </View>
            )}
            <View style={{ backgroundColor: t.soft, borderRadius: 18, padding: 14 }}>
              <T size={13} color={t.body} style={{ lineHeight: 19 }}><T w="black" size={13}>Why: </T>{info.why}</T>
            </View>
            <Press onPress={() => { onClose(); onChart(s.asset); }} style={{ backgroundColor: "#121319", borderRadius: 999, paddingVertical: 14, alignItems: "center" }}>
              <T w="black" color="#fff">See it on the chart</T>
            </Press>
            <T size={11} color={t.muted} style={{ textAlign: "center" }}>{`Sizes are scaled to your capital · signal #${s.id ?? "—"} · ${s.label}`}</T>
          </View>
        </ScrollView>
      </View>
    </Modal>
  );
}
