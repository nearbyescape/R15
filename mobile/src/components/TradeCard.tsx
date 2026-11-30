import { useWindowDimensions, View } from "react-native";
import Animated, { FadeInDown, LinearTransition } from "react-native-reanimated";
import Svg, { Circle, Defs, Line, LinearGradient, Path, Stop } from "react-native-svg";
import { NAME } from "../config";
import { price, usd } from "../format";
import { liveView } from "../signalLive";
import { useTheme } from "../theme";
import type { ChartData, Position, SignalEvent, Tick } from "../types";
import { dur, useNow } from "./HoldGuide";
import { PriceBar } from "./PriceBar";
import { Flash, Pill, T } from "./ui";

const TICKER: Record<string, string> = { BTC: "BTC", ETH: "ETH", GOLD: "XAU", SILVER: "XAG" };
const BADGE: Record<string, string> = { BTC: "#F7931A", ETH: "#627EEA", GOLD: "#C9A227", SILVER: "#9BA3AF" };
const short = (s: number) => dur(s).split(" ").slice(0, 2).join(" ");

/** Price since entry (4h closes + live), entry and stop lines, profit side shaded. */
function TradePath({ p, chart, live, width }: { p: Position; chart?: ChartData; live: number; width: number }) {
  const t = useTheme();
  const H = 70, closes = (chart?.candles ?? []).filter((c) => c.time >= p.opened - 4 * 3600).map((c) => c.close);
  const ys = [p.entry, ...closes, live];
  if (ys.length < 3) return null;
  const lo = Math.min(...ys, p.stop), hi = Math.max(...ys, p.stop), span = hi - lo || 1;
  const y = (v: number) => 6 + (1 - (v - lo) / span) * (H - 12);
  const x = (i: number) => (i / (ys.length - 1)) * (width - 6);
  const line = ys.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const col = p.r >= 0 ? t.gain : t.loss, id = `tp${p.label.replace(":", "")}`;
  return (
    <Svg width={width} height={H}>
      <Defs><LinearGradient id={id} x1="0" y1={p.side === "LONG" ? "0" : "1"} x2="0" y2={p.side === "LONG" ? "1" : "0"}>
        <Stop offset="0" stopColor={col} stopOpacity={0.28} /><Stop offset="1" stopColor={col} stopOpacity={0} /></LinearGradient></Defs>
      <Path d={`${line} L${x(ys.length - 1)},${y(p.entry)} L0,${y(p.entry)} Z`} fill={`url(#${id})`} />
      <Line x1={0} x2={width} y1={y(p.entry)} y2={y(p.entry)} stroke={t.ink} strokeOpacity={0.35} strokeDasharray="4,4" />
      <Line x1={0} x2={width} y1={y(p.stop)} y2={y(p.stop)} stroke={t.loss} strokeOpacity={0.8} strokeDasharray="2,3" />
      <Path d={line} stroke={col} strokeWidth={2} fill="none" strokeLinejoin="round" />
      <Circle cx={x(ys.length - 1)} cy={y(live)} r={3.5} fill={col} />
    </Svg>
  );
}

/** One open trade: result, its path since entry, the levels, the risk/profit bar and the timing. */
export function TradeCard({ p, chart, tick, i }: { p: Position; chart?: ChartData; tick?: Tick; i: number }) {
  const t = useTheme();
  const now = useNow();
  const { width: sw } = useWindowDimensions();
  const long = p.side === "LONG", good = p.r >= 0, live = tick?.price ?? p.mark;
  const v = liveView({ type: "FILLED", ts: 0, asset: p.asset, label: p.label, title: "", body: "", side: p.side } as SignalEvent, [p], [], tick?.price);
  const held = now - p.opened, typical = p.hold_median_h * 3600, review = p.hold_p90_h * 3600;
  const heldFrac = review ? Math.min(1, held / review) : 0, typFrac = review ? Math.min(1, typical / review) : 0;
  const stat = (k: string, val: string, c?: string, right = false) => (
    <View style={{ flex: 1, alignItems: right ? "flex-end" : "flex-start" }}>
      <T size={9.5} w="bold" color={t.muted}>{k}</T><T size={12.5} w="black" color={c ?? t.ink}>{val}</T>
    </View>
  );
  return (
    <Animated.View entering={FadeInDown.delay(Math.min(i, 6) * 50).springify().damping(18)} layout={LinearTransition}
      style={{ backgroundColor: t.card, borderRadius: 22, borderWidth: 1, borderColor: good ? t.gainSoft : t.lossSoft, overflow: "hidden" }}>
      <View style={{ height: 4, backgroundColor: good ? t.gain : t.loss, opacity: 0.7 }} />
      <View style={{ flexDirection: "row", alignItems: "center", gap: 10, padding: 14, paddingBottom: 6 }}>
        <View style={{ width: 40, height: 40, borderRadius: 20, backgroundColor: BADGE[p.asset] ?? t.ink, alignItems: "center", justifyContent: "center" }}>
          <T w="black" size={11} color="#fff">{TICKER[p.asset] ?? p.asset}</T>
        </View>
        <View style={{ flex: 1 }}>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
            <T w="black" size={15}>{NAME[p.asset]}</T>
            <Pill label={`${long ? "▲" : "▼"} ${p.side}`} bg={long ? t.gainSoft : t.lossSoft} color={long ? t.gain : t.loss} style={{ paddingVertical: 2, paddingHorizontal: 8 }} />
          </View>
          <T size={11.5} w="semibold" color={t.muted}>{`${p.sleeve}-bar · opened ${short(held)} ago`}</T>
        </View>
        <View style={{ alignItems: "flex-end" }}>
          <T w="black" size={22} color={good ? t.gain : t.loss}>{`${p.r >= 0 ? "+" : ""}${p.r.toFixed(2)}R`}</T>
          <T w="bold" size={11.5} color={good ? t.gain : t.loss}>{`${p.pnl >= 0 ? "+" : ""}${usd(p.pnl)} USDT`}</T>
        </View>
      </View>
      <TradePath p={p} chart={chart} live={live} width={sw - 32 - 2} />
      <View style={{ flexDirection: "row", paddingHorizontal: 14, marginTop: 6 }}>
        {stat("ENTRY", price(p.entry, p.asset))}
        <View style={{ flex: 1 }}><T size={9.5} w="bold" color={t.muted}>LIVE</T><Flash value={live} text={price(live, p.asset)} size={12.5} /></View>
        {stat("STOP", price(p.stop, p.asset), t.loss)}
        {stat("SIZE", p.qty.toFixed(4), undefined, true)}
      </View>
      <View style={{ paddingHorizontal: 14 }}><PriceBar v={v} asset={p.asset} legend={false} /></View>
      <View style={{ marginTop: 12, backgroundColor: t.soft, padding: 14, gap: 8 }}>
        <View style={{ flexDirection: "row", flexWrap: "wrap", columnGap: 12 }}>
          <T size={12} w="semibold" color={t.body}>{`⏱ stop update in `}<T size={12} w="black">{dur(p.next_stop_update - now)}</T></T>
          {p.locked_in ? <T size={12} w="black" color={t.gain}>🔒 profit locked</T> : <T size={12} w="black" color={t.loss}>{`max loss ${usd(p.risk_to_stop)}`}</T>}
        </View>
        <View style={{ height: 6, borderRadius: 3, backgroundColor: t.line }}>
          <View style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${heldFrac * 100}%`, borderRadius: 3, backgroundColor: held > review ? t.info : t.limeDeep }} />
          <View style={{ position: "absolute", left: `${typFrac * 100}%`, top: -4, bottom: -4, width: 2, borderRadius: 1, backgroundColor: t.ink }} />
        </View>
        <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
          <T size={10.5} color={t.muted}>{`held ${short(held)}`}</T>
          <T size={10.5} color={t.muted}>{`typical ${(p.hold_median_h / 24).toFixed(1)}d`}</T>
          <T size={10.5} color={t.muted}>{p.review_by - now > 0 ? `review in ${short(p.review_by - now)}` : "past review time"}</T>
        </View>
        <T size={11.5} color={t.body} style={{ lineHeight: 16 }}>
          {(held < typical ? "Still young: let the stop do the work." : held < review ? "Past the typical exit: this is where the big winners come from." : "A long, strong trend: keep it, and make sure the stop is set on Binance.") + " Keep it open until the stop is hit."}
        </T>
      </View>
    </Animated.View>
  );
}
