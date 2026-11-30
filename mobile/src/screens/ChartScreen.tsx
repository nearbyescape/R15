import { useState } from "react";
import { ScrollView, View } from "react-native";
import Animated, { useAnimatedStyle, withSpring } from "react-native-reanimated";
import { CandleChart } from "../components/CandleChart";
import { Card, Flash, LiveDot, Press, T } from "../components/ui";
import { Mode, MODE_LABEL, MODES, msClock } from "../liveCandles";
import { TickChart } from "../components/TickChart";
import { useLiveCandles } from "../useLiveCandles";
import { ASSETS, NAME, SYMBOL } from "../config";
import { price } from "../format";
import { CHART_KEY } from "../learn";
import { useTheme } from "../theme";
import type { useLive } from "../useLive";

export function ChartScreen({ d, asset, setAsset }: { d: ReturnType<typeof useLive>; asset: string; setAsset: (a: string) => void }) {
  const t = useTheme();
  const data = d.charts[asset];
  const tick = d.ticks[asset];
  const [mode, setMode] = useState<Mode>("tick");
  const interval = mode === "tick" ? "1m" : mode;
  const { candles, source } = useLiveCandles(asset, interval, tick, data?.candles);
  const live = tick?.price ?? candles.at(-1)?.close ?? data?.candles.at(-1)?.close ?? 0;
  const lv = data?.levels;
  const up = lv?.ema200 != null && live > lv.ema200;
  const i = ASSETS.indexOf(asset as any);
  const ind = useAnimatedStyle(() => ({ transform: [{ translateX: withSpring(i * 78, { damping: 18, stiffness: 220 }) }] }));
  return (
    <ScrollView contentContainerStyle={{ padding: 16, gap: 14, paddingBottom: 120 }}>
      <View style={{ flexDirection: "row", backgroundColor: t.soft, borderRadius: 999, padding: 4, alignSelf: "flex-start" }}>
        <Animated.View style={[{ position: "absolute", top: 4, left: 4, width: 78, bottom: 4, borderRadius: 999, backgroundColor: "#121319" }, ind]} />
        {ASSETS.map((a) => (
          <Press key={a} onPress={() => setAsset(a)} style={{ width: 78, paddingVertical: 8, alignItems: "center" }}>
            <T w="black" size={13} color={asset === a ? "#fff" : t.body}>{a}</T>
          </Press>
        ))}
      </View>
      <Card style={{ padding: 16 }}>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
          <LiveDot color={source === "live" ? t.gain : source === "loading" ? t.muted : t.loss} />
          <T size={12} w="semibold" color={t.muted}>{`${NAME[asset]} · ${SYMBOL[asset]} perp · ${mode === "tick" ? "every trade" : interval}`}</T>
        </View>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 8, marginTop: 2, marginBottom: 10 }}>
          <Flash value={live} text={price(live, asset)} size={26} />
          {tick ? <T size={12} color={t.muted}>{`${msClock(tick.ts)}\n${tick.latency} ms delay`}</T> : null}
        </View>
        <View style={{ flexDirection: "row", backgroundColor: t.soft, borderRadius: 999, padding: 3, alignSelf: "flex-start", marginBottom: 10 }}>
          {MODES.map((v) => (
            <Press key={v} onPress={() => setMode(v)} style={{ paddingHorizontal: 12, paddingVertical: 6, borderRadius: 999, backgroundColor: mode === v ? t.card : "transparent" }}>
              <T w="black" size={12} color={mode === v ? t.ink : t.muted}>{MODE_LABEL[v]}</T>
            </Press>
          ))}
        </View>
        {mode === "tick" ? <TickChart asset={asset} buf={d.trades[asset]} data={data} />
          : candles.length ? <CandleChart asset={asset} candles={candles} data={data} interval={interval} />
          : <View style={{ height: 300, borderRadius: 16, backgroundColor: t.soft, alignItems: "center", justifyContent: "center", padding: 20 }}>
              <T size={13} w="semibold" color={t.muted} style={{ textAlign: "center" }}>{source === "error" ? "Live candles are unavailable right now. Try 4h." : "Loading live candles…"}</T>
            </View>}
        <T size={11} color={t.muted} style={{ marginTop: 6 }}>
          {mode === "tick" ? "Every Binance futures trade as it happens, with millisecond times. Signals are decided on 4h closes."
            : source === "engine" ? "Showing the engine's closed 4h bars. " : "Live Binance futures candles, updated on every trade. "}
          {mode !== "tick" && interval !== "4h" ? "Signals are decided on 4h closes; the lines are the engine's 4h levels." : ""}
        </T>
      </Card>
      <Card style={{ padding: 16, gap: 10 }}>
        <T w="black" size={16}>How to read this chart</T>
        {CHART_KEY.map(([c, name, what]) => (
          <View key={name} style={{ flexDirection: "row", gap: 10 }}>
            <View style={{ width: 18, height: 3, borderRadius: 2, backgroundColor: c, marginTop: 9 }} />
            <View style={{ flex: 1 }}><T w="bold" size={13}>{name}</T><T size={12} color={t.body}>{what}</T></View>
          </View>
        ))}
      </Card>
      {lv && (
        <Card style={{ padding: 16, gap: 10 }}>
          <T w="black" size={16}>{up ? "Uptrend · watching for breakouts" : "Downtrend · watching for breakdowns"}</T>
          {Object.entries(up ? lv.upper : lv.lower).filter(([, v]) => v != null).map(([n, v]) => {
            const dist = (100 * ((v as number) - live)) / live;
            return (
              <View key={n} style={{ flexDirection: "row", justifyContent: "space-between" }}>
                <T color={t.body}>{`${n}-bar ${up ? "breakout" : "breakdown"}`}</T>
                <T w="bold">{`${price(v as number, asset)}  `}<T size={12} color={Math.abs(dist) < 1 ? t.limeDeep : t.muted}>{`${dist >= 0 ? "+" : ""}${dist.toFixed(2)}%`}</T></T>
              </View>
            );
          })}
        </Card>
      )}
    </ScrollView>
  );
}
