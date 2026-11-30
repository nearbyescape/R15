import { useEffect } from "react";
import { View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withSpring } from "react-native-reanimated";
import { price } from "../format";
import { barGeometry, fmtR, LiveView } from "../signalLive";
import { useTheme } from "../theme";
import { T } from "./ui";

/** The trade in R (1R = risk at entry): risk left, profit right (shorts mirrored); darker green = profit locked by the stop. */
export function PriceBar({ v, asset, legend = true }: { v: LiveView; asset: string; legend?: boolean }) {
  const t = useTheme();
  const b = barGeometry(v);
  const pos = useSharedValue(50);
  const target = b && b.nowR != null ? b.pct(b.nowR) : null;
  useEffect(() => { if (target != null) pos.value = withSpring(target, { damping: 20, stiffness: 160 }); }, [target, pos]);
  const dotStyle = useAnimatedStyle(() => ({ left: `${pos.value}%` }));
  if (!b) return null;
  const { pct } = b;
  const dot = v.kind === "open" ? (b.nowR! >= 0 ? t.gain : t.loss) : t.ink;
  const entryWord = v.kind === "order" || (v.kind === "gone" && v.exit == null && v.risk == null) ? "Limit" : "Entry";
  const seg = (from: number, to: number, color: string) => ({ position: "absolute" as const, top: 0, bottom: 0, left: `${from}%` as const, width: `${Math.max(0, to - from)}%` as const, backgroundColor: color });
  const tick = (at: number, color: string, w = 2) => ({ position: "absolute" as const, left: `${at}%` as const, top: -4, bottom: -4, width: w, marginLeft: -w / 2, borderRadius: 1, backgroundColor: color });
  const Legend = ({ c, text, round = false }: { c: string; text: string; round?: boolean }) => (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }}>
      <View style={round ? { width: 8, height: 8, borderRadius: 4, backgroundColor: c } : { width: 2, height: 10, borderRadius: 1, backgroundColor: c }} />
      <T size={11} w="semibold" color={c}>{text}</T>
    </View>
  );
  return (
    <View style={{ marginTop: 10 }}>
      <View style={{ height: 10, borderRadius: 5, backgroundColor: t.gainSoft, overflow: "visible" }}>
        <View style={{ ...seg(0, pct(-1), t.lossSoft), opacity: 0.5, borderTopLeftRadius: 5, borderBottomLeftRadius: 5 }} />
        <View style={seg(pct(-1), pct(0), t.lossSoft)} />
        {b.locked && <View style={{ ...seg(pct(0), pct(b.stopR), t.gain), opacity: 0.35 }} />}
        {b.rs.map((k) => <View key={k} style={{ ...tick(pct(k), t.gain, 1), top: 0, bottom: 0, opacity: 0.6 }} />)}
        <View style={tick(pct(b.stopR), t.loss)} />
        <View style={tick(pct(0), t.ink)} />
        {b.exitR != null && <View style={{ position: "absolute", top: -2, left: `${pct(b.exitR)}%`, marginLeft: -7, width: 14, height: 14, borderRadius: 7, borderWidth: 2, borderColor: t.card, backgroundColor: b.exitR >= 0 ? t.gain : t.loss }} />}
        {b.nowR != null && <Animated.View style={[{ position: "absolute", top: -3, marginLeft: -8, width: 16, height: 16, borderRadius: 8, borderWidth: 2, borderColor: t.card, backgroundColor: dot }, dotStyle]} />}
      </View>
      <View style={{ flexDirection: "row", justifyContent: "space-between", marginTop: 4 }}>
        <T size={9} w="bold" color={t.muted}>← RISK</T><T size={9} w="bold" color={t.muted}>PROFIT →</T>
      </View>
      {legend && <View style={{ flexDirection: "row", flexWrap: "wrap", columnGap: 12, rowGap: 2, marginTop: 2 }}>
        <Legend c={t.loss} text={`Stop ${price(v.stop, asset)}${b.locked ? ` (locks ${fmtR(b.stopR)})` : ""}`} />
        <Legend c={t.ink} text={`${entryWord} ${price(v.entry, asset)}`} />
        {b.nowR != null && <Legend round c={dot === t.ink ? t.ink : dot} text={`Now ${price(v.now, asset)}${v.kind === "open" ? ` (${fmtR(b.nowR)})` : ""}`} />}
        {b.exitR != null && <Legend round c={b.exitR >= 0 ? t.gain : t.loss} text={`Exit ${price(v.exit, asset)}`} />}
      </View>}
    </View>
  );
}
