import { Image, ScrollView, View } from "react-native";
import Animated, { FadeInDown, FadeInUp } from "react-native-reanimated";
import { CountdownRing } from "../components/CountdownRing";
import { ActivityRow } from "../components/Items";
import { Sparkline } from "../components/Sparkline";
import { Card, Flash, LiveDot, Pill, T } from "../components/ui";
import { pct, price, usd } from "../format";
import { useTheme } from "../theme";
import type { useLive } from "../useLive";

export function Home({ d, onOpenChart }: { d: ReturnType<typeof useLive>; onOpenChart: (a: string) => void }) {
  const t = useTheme();
  const markets = d.overview?.markets ?? [];
  return (
    <ScrollView contentContainerStyle={{ padding: 16, gap: 14, paddingBottom: 120 }}>
      <Animated.View entering={FadeInUp.duration(500)} style={{ backgroundColor: t.hero, borderRadius: 26, padding: 20, overflow: "hidden" }}>
        <Image source={require("../../assets/emblem-white.png")} accessibilityIgnoresInvertColors
          style={{ position: "absolute", right: -46, top: -40, width: 190, height: 190, opacity: 0.08, transform: [{ rotate: "-12deg" }] }} />
        <Pill label="BTC · ETH · GOLD · SILVER · 4H" bg="rgba(200,238,85,0.15)" color="#C8EE55" />
        <T w="black" size={30} color="#fff" style={{ marginTop: 12, lineHeight: 34 }}>Trend signals,{"\n"}<T w="black" size={30} color="#C8EE55">live.</T></T>
        <View style={{ flexDirection: "row", alignItems: "center", marginTop: 16, gap: 16 }}>
          <CountdownRing />
          <View style={{ flex: 1, gap: 6 }}>
            <T size={11} w="bold" color="rgba(255,255,255,0.55)">NEXT 4H CLOSE</T>
            <T size={13} color="rgba(255,255,255,0.85)">Engine scans every market 20 s after the bar closes.</T>
            <T size={12} w="bold" color="#C8EE55">{`${d.overview?.positions ?? 0} open · ${d.overview?.orders ?? 0} pending`}</T>
          </View>
        </View>
        <View style={{ flexDirection: "row", gap: 8, marginTop: 16 }}>
          {[["Paper equity", d.performance ? usd(d.performance.equity_now).split(".")[0] : "—"], ["Return", d.performance ? pct(d.performance.return_pct) : "—"], ["Feed", d.feed === "live" ? `${d.stats.latency} ms` : d.feed]].map(([k, v]) => (
            <View key={k} style={{ flex: 1, backgroundColor: "rgba(255,255,255,0.06)", borderRadius: 16, padding: 10 }}>
              <T size={10} w="bold" color="rgba(255,255,255,0.5)">{k.toUpperCase()}</T>
              <T w="black" size={15} color="#fff" numberOfLines={1}>{v}</T>
            </View>
          ))}
        </View>
      </Animated.View>

      {markets.map((m, i) => {
        const live = d.ticks[m.asset]?.price ?? m.price;
        const ch = m.change_24h_pct + (100 * (live - m.price)) / m.price;
        return (
          <Animated.View key={m.asset} entering={FadeInDown.delay(100 + i * 70).springify().damping(18)}>
            <Card style={{ padding: 16 }}>
              <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }} onTouchEnd={() => onOpenChart(m.asset)}>
                <View style={{ gap: 4 }}>
                  <T size={12} w="semibold" color={t.muted}>{`${m.symbol} · perp`}</T>
                  <T w="black" size={18}>{m.name}</T>
                  <Flash value={live} text={`$${price(live, m.asset)}`} size={22} />
                  <T w="bold" size={13} color={ch >= 0 ? t.gain : t.loss}>{`${pct(ch)} 24h`}</T>
                </View>
                <View style={{ alignItems: "flex-end", gap: 8 }}>
                  <Pill label={m.trend === "up" ? "Uptrend" : "Downtrend"} bg={m.trend === "up" ? t.gainSoft : t.lossSoft} color={m.trend === "up" ? t.gain : t.loss} />
                  <Sparkline data={[...m.spark.slice(0, -1), live]} up={ch >= 0} />
                </View>
              </View>
            </Card>
          </Animated.View>
        );
      })}

      <Card style={{ paddingVertical: 12 }}>
        <View style={{ flexDirection: "row", alignItems: "center", paddingHorizontal: 16, paddingBottom: 6, gap: 8 }}>
          <LiveDot color={d.engineUp ? t.gain : t.loss} />
          <T w="black" size={17}>Machine activity</T>
          <T size={12} w="semibold" color={t.muted} style={{ marginLeft: "auto" }}>{`${d.stats.tps} trades/s · ${d.stats.latency} ms`}</T>
        </View>
        {feedForPhone(d.activity).map((a) => <ActivityRow key={String(a.id)} a={a} />)}
        {!d.activity.length && <T color={t.muted} style={{ padding: 16 }}>Connecting to the engine…</T>}
      </Card>
    </ScrollView>
  );
}

/** Newest first; the 30-second "watch" heartbeat and live checks collapse to their latest entry per asset. */
function feedForPhone(all: ReturnType<typeof useLive>["activity"]) {
  const seen = new Set<string>();
  const out = [];
  for (const a of [...all].reverse()) {
    const key = a.stage === "watch" ? "watch" : a.stage === "watch.live" ? `live:${a.asset}` : "";
    if (key) { if (seen.has(key)) continue; seen.add(key); }
    out.push(a);
    if (out.length >= 25) break;
  }
  return out;
}
