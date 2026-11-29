import { useEffect, useState } from "react";
import { View } from "react-native";
import Animated, { useAnimatedStyle, withTiming } from "react-native-reanimated";
import { usd } from "../format";
import type { Position } from "../types";
import { useTheme } from "../theme";
import { T } from "./ui";

export const dur = (sec: number) => {
  const s = Math.max(0, Math.floor(sec)), d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60), ss = s % 60;
  return d ? `${d}d ${h}h ${m}m` : h ? `${h}h ${String(m).padStart(2, "0")}m ${String(ss).padStart(2, "0")}s` : `${m}m ${String(ss).padStart(2, "0")}s`;
};
export function useNow(ms = 1000) {
  const [n, setN] = useState(Date.now() / 1000);
  useEffect(() => { const t = setInterval(() => setN(Date.now() / 1000), ms); return () => clearInterval(t); }, [ms]);
  return n;
}

/** How long to keep an open trade: the rule, the next stop update and the typical holding window. */
export function HoldGuide({ p }: { p: Position }) {
  const t = useTheme();
  const now = useNow();
  const held = now - p.opened, typical = p.hold_median_h * 3600, review = p.hold_p90_h * 3600;
  const frac = Math.min(1, held / review), typFrac = Math.min(1, typical / review);
  const phase = held < typical ? "early" : held < review ? "mature" : "long";
  const bar = useAnimatedStyle(() => ({ width: withTiming(`${frac * 100}%`, { duration: 600 }) }));
  return (
    <View style={{ backgroundColor: t.soft, borderRadius: 16, padding: 12, marginTop: 10 }}>
      <T w="black" size={13}>Keep it open until the stop is hit</T>
      <T size={12} color={t.body} style={{ marginTop: 2 }}>Next stop update in <T w="black" size={12}>{dur(p.next_stop_update - now)}</T></T>
      <T size={12} w="semibold" color={p.locked_in ? t.gain : t.loss} style={{ marginTop: 2 }}>{p.locked_in ? "🔒 Stop is past entry: profit locked" : `Max loss if stopped now: ${usd(p.risk_to_stop)} USDT`}</T>
      <View style={{ height: 9, borderRadius: 5, backgroundColor: t.line, marginTop: 10, overflow: "visible" }}>
        <Animated.View style={[{ height: 9, borderRadius: 5, backgroundColor: phase === "long" ? t.info : t.limeDeep }, bar]} />
        <View style={{ position: "absolute", left: `${typFrac * 100}%`, top: -3, width: 2, height: 15, backgroundColor: t.ink }} />
      </View>
      <View style={{ flexDirection: "row", justifyContent: "space-between", marginTop: 5 }}>
        <T size={10} color={t.muted}>{`Held ${dur(held)}`}</T>
        <T size={10} color={t.muted}>{`Typical ${(p.hold_median_h / 24).toFixed(1)}d`}</T>
        <T size={10} color={p.review_by - now > 0 ? t.muted : t.info}>{p.review_by - now > 0 ? `Review in ${dur(p.review_by - now)}` : "Past review time"}</T>
      </View>
      <T size={12} color={t.body} style={{ marginTop: 6, lineHeight: 17 }}>
        {phase === "early" ? `Still young: half of past ${p.sleeve}-bar trades closed within ${(p.hold_median_h / 24).toFixed(1)} days. Let the stop work.`
          : phase === "mature" ? "Past the typical exit: this is where big winners come from. Move the stop at every 4h close."
          : `Longer than 90% of past ${p.sleeve}-bar trades: a strong trend. Keep it, and make sure the stop is set on Binance.`}
      </T>
    </View>
  );
}
