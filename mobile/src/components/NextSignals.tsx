import { useEffect, useState } from "react";
import { View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withSpring } from "react-native-reanimated";
import { ASSETS, BAR_SECONDS } from "../config";
import { price } from "../format";
import { nextTrigger } from "../signalLive";
import { useTheme } from "../theme";
import type { ChartData, Tick } from "../types";
import { Card, T } from "./ui";

const dur = (s: number) => { s = Math.max(0, Math.floor(s)); const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  return h ? `${h}h ${String(m).padStart(2, "0")}m` : `${m}m ${String(s % 60).padStart(2, "0")}s`; };

function Fill({ frac, color }: { frac: number; color: string }) {
  const w = useSharedValue(frac * 100);
  useEffect(() => { w.value = withSpring(frac * 100, { damping: 22, stiffness: 140 }); }, [frac, w]);
  const a = useAnimatedStyle(() => ({ width: `${w.value}%` }));
  return <Animated.View style={[{ position: "absolute", left: 0, top: 0, bottom: 0, borderRadius: 4, backgroundColor: color }, a]} />;
}

/** How close every market is to its next signal, live, with the countdown to the deciding 4h close. */
export function NextSignals({ charts, ticks }: { charts: Record<string, ChartData>; ticks: Record<string, Tick> }) {
  const t = useTheme();
  const [now, setNow] = useState(Date.now() / 1000);
  useEffect(() => { const i = setInterval(() => setNow(Date.now() / 1000), 1000); return () => clearInterval(i); }, []);
  const close = Math.ceil(now / BAR_SECONDS) * BAR_SECONDS - now;
  return (
    <Card style={{ padding: 14, gap: 10 }}>
      <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
        <T w="black" size={12} color={t.muted}>NEXT SIGNALS</T>
        <T size={12} color={t.muted}>4h close in <T w="black" size={12}>{dur(close)}</T></T>
      </View>
      {ASSETS.map((a) => {
        const tr = nextTrigger(a, charts[a], ticks[a]?.price ?? charts[a]?.candles.at(-1)?.close);
        if (!tr) return <View key={a} style={{ height: 30, borderRadius: 8, backgroundColor: t.soft }} />;
        const frac = tr.crossed ? 1 : Math.max(0.04, 1 - Math.min(tr.dist, 3) / 3);
        return (
          <View key={a} style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
            <View style={{ width: 62 }}>
              <T w="black" size={13}>{a}</T>
              <T size={10.5} color={t.muted}>{price(tr.price, a)}</T>
            </View>
            <View style={{ flex: 1 }}>
              <View style={{ height: 8, borderRadius: 4, backgroundColor: t.soft, overflow: "hidden" }}>
                <Fill frac={frac} color={tr.crossed ? t.lime : tr.up ? t.gain : t.loss} />
              </View>
              <T size={10.5} w={tr.crossed ? "black" : "semibold"} color={tr.crossed ? t.ink : t.body} style={{ marginTop: 3 }} numberOfLines={2}>
                {tr.crossed
                  ? `${tr.up ? "▲" : "▼"} Beyond the ${tr.n}-bar ${tr.up ? "high" : "low"} ${price(tr.level, a)}: ${tr.up ? "long" : "short"} signal if the 4h closes here`
                  : `${tr.up ? "▲" : "▼"} ${tr.dist.toFixed(2)}% to the ${tr.n}-bar ${tr.up ? "breakout" : "breakdown"} at ${price(tr.level, a)}`}
              </T>
            </View>
          </View>
        );
      })}
    </Card>
  );
}
