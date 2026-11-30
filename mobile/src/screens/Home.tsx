import { ScrollView, View } from "react-native";
import Animated, { FadeInDown, FadeInUp } from "react-native-reanimated";
import { dur, useNow } from "../components/HoldGuide";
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
      <Animated.View entering={FadeInUp.duration(400)}><StatusStrip d={d} /></Animated.View>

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

/** Minimal status: open P&L, return, trades and the next 4h close, with a hairline progress bar. */
function StatusStrip({ d }: { d: ReturnType<typeof useLive> }) {
  const t = useTheme();
  const now = useNow(1000);
  const BAR = 4 * 3600, next = Math.ceil(now / BAR) * BAR, frac = 1 - (next - now) / BAR;
  const pnl = d.positions.reduce((s, p) => s + p.pnl, 0), r = d.positions.reduce((s, p) => s + p.r, 0);
  const cell = (label: string, value: string, sub: string, color?: string, dot = false) => (
    <View style={{ width: "50%", padding: 14, gap: 2 }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>{dot ? <LiveDot color={t.gain} /> : null}<T size={10} w="bold" color={t.muted}>{label}</T></View>
      <T w="black" size={22} color={color ?? t.ink}>{value}</T>
      <T size={11} w="semibold" color={t.muted} numberOfLines={1}>{sub}</T>
    </View>
  );
  return (
    <Card style={{ overflow: "hidden" }}>
      <View style={{ flexDirection: "row", flexWrap: "wrap" }}>
        {cell("OPEN P&L", `${pnl >= 0 ? "+" : ""}${usd(pnl)}`, `USDT · ${r >= 0 ? "+" : ""}${r.toFixed(2)}R`, pnl >= 0 ? t.gain : t.loss, true)}
        {cell("RETURN", d.performance ? pct(d.performance.return_pct) : "—", "paper account")}
        {cell("TRADES", `${d.positions.length} open`, d.orders.length ? `${d.orders.length} order(s) to place` : "no orders pending")}
        {cell("NEXT 4H CLOSE", dur(next - now), d.feed === "live" ? `live feed · ${d.stats.latency} ms` : `feed ${d.feed}`)}
      </View>
      <View style={{ height: 3, backgroundColor: t.soft }}><View style={{ height: 3, width: `${frac * 100}%`, backgroundColor: t.limeDeep }} /></View>
    </Card>
  );
}
