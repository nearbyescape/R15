import { ScrollView, View } from "react-native";
import { dur, useNow } from "../components/HoldGuide";
import { TradeCard } from "../components/TradeCard";
import { Card, Pill, T } from "../components/ui";
import { NAME } from "../config";
import { price, usd } from "../format";
import { useTheme } from "../theme";
import type { useLive } from "../useLive";

export function Positions({ d }: { d: ReturnType<typeof useLive> }) {
  const t = useTheme();
  const now = useNow();
  const total = d.positions.reduce((s, p) => s + p.pnl, 0);
  const locked = d.positions.filter((p) => p.locked_in).length;
  const atRisk = d.positions.reduce((s, p) => s + (p.locked_in ? 0 : p.risk_to_stop), 0);
  return (
    <ScrollView contentContainerStyle={{ padding: 16, gap: 12, paddingBottom: 120 }}>
      <Card style={{ padding: 16 }}>
        <T size={11} w="bold" color={t.muted}>OPEN P&L · SIZED FOR YOUR CAPITAL</T>
        <T w="black" size={28} color={total >= 0 ? t.gain : t.loss}>{`${total >= 0 ? "+" : ""}${usd(total)} USDT`}</T>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: 8 }}>
          <Pill label={`${d.positions.length} open`} bg={t.soft} color={t.body} />
          {locked ? <Pill label={`🔒 ${locked} profit-locked`} bg={t.gainSoft} color={t.gain} /> : null}
          {atRisk > 0 ? <Pill label={`${usd(atRisk)} USDT at risk`} bg={t.lossSoft} color={t.loss} />
            : d.positions.length ? <Pill label="no capital at risk" bg={t.gainSoft} color={t.gain} /> : null}
        </View>
      </Card>
      {d.orders.map((o) => {
        const live = d.ticks[o.asset]?.price, away = live ? (100 * (o.side === "LONG" ? live - o.price : o.price - live)) / o.price : null;
        return (
          <Card key={o.label} style={{ padding: 14, borderColor: t.limeDeep, gap: 8 }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Pill label="PLACE ORDER" bg={t.lime} color="#121319" />
              <T w="black" color={o.side === "LONG" ? t.gain : t.loss}>{o.side}</T>
              <T w="black">{NAME[o.asset]}</T>
            </View>
            <View style={{ flexDirection: "row" }}>
              {[["LIMIT", price(o.price, o.asset)], ["STOP", price(o.stop, o.asset)], ["SIZE", o.qty.toFixed(4)], ["RISK", usd(o.risk_usdt)]].map(([k, v]) => (
                <View key={k} style={{ flex: 1 }}><T size={9.5} w="bold" color={t.muted}>{k}</T><T size={13} w="black" color={k === "STOP" ? t.loss : t.ink}>{v}</T></View>
              ))}
            </View>
            <T size={12} w="bold" color={o.expires - now < 900 ? t.loss : t.body}>
              {(o.expires - now > 0 ? `Valid ${dur(o.expires - now)} · cancel if not filled` : "Expired · cancel this order") + (away != null ? ` · ${away > 0 ? `${away.toFixed(2)}% from limit` : "at the limit"}` : "")}</T>
          </Card>
        );
      })}
      {d.positions.map((p, i) => <TradeCard key={p.label} p={p} chart={d.charts[p.asset]} tick={d.ticks[p.asset]} i={i} />)}
      {!d.positions.length && (
        <Card style={{ padding: 28, alignItems: "center" }}>
          <T w="black" size={16}>No open trades</T>
          <T size={12} color={t.muted} style={{ marginTop: 6, textAlign: "center", lineHeight: 17 }}>KorouX is watching BTC, ETH, Gold and Silver. A trade opens when a 4h close breaks out; you'll get the order here and as an alert.</T>
        </Card>
      )}
    </ScrollView>
  );
}
