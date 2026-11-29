import { ScrollView, View } from "react-native";
import Animated, { useAnimatedStyle, withSpring } from "react-native-reanimated";
import { CandleChart } from "../components/CandleChart";
import { Card, Flash, Press, T } from "../components/ui";
import { ASSETS, NAME, SYMBOL } from "../config";
import { price } from "../format";
import { CHART_KEY } from "../learn";
import { useTheme } from "../theme";
import type { useLive } from "../useLive";

export function ChartScreen({ d, asset, setAsset }: { d: ReturnType<typeof useLive>; asset: string; setAsset: (a: string) => void }) {
  const t = useTheme();
  const data = d.charts[asset];
  const tick = d.ticks[asset];
  const live = tick?.price ?? data?.candles.at(-1)?.close ?? 0;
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
        <T size={12} w="semibold" color={t.muted}>{`${NAME[asset]} · ${SYMBOL[asset]} perp · 4h`}</T>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 8, marginTop: 2, marginBottom: 10 }}>
          <Flash value={live} text={price(live, asset)} size={26} />
          {tick ? <T size={12} color={t.muted}>{`${tick.latency} ms`}</T> : null}
        </View>
        {data ? <CandleChart data={data} tick={tick} kline={d.klines[asset]} /> : <View style={{ height: 300, borderRadius: 16, backgroundColor: t.soft }} />}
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
