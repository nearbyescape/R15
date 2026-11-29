import { ScrollView, View } from "react-native";
import { HoldGuide, dur, useNow } from "../components/HoldGuide";
import { PositionCard } from "../components/Items";
import { Card, T } from "../components/ui";
import { NAME } from "../config";
import { price, usd } from "../format";
import { useTheme } from "../theme";
import type { useLive } from "../useLive";

export function Positions({ d }: { d: ReturnType<typeof useLive> }) {
  const t = useTheme();
  const now = useNow();
  const total = d.positions.reduce((s, p) => s + p.pnl, 0);
  return (
    <ScrollView contentContainerStyle={{ padding: 16, gap: 12, paddingBottom: 120 }}>
      <Card style={{ padding: 16 }}>
        <T size={11} w="bold" color={t.muted}>OPEN P&L · SIZED FOR YOUR CAPITAL</T>
        <T w="black" size={26} color={total >= 0 ? t.gain : t.loss}>{`${total >= 0 ? "+" : ""}${usd(total)} USDT`}</T>
      </Card>
      {d.orders.length > 0 && (
        <Card style={{ padding: 16, gap: 8 }}>
          <T w="black" size={16}>Pending limit orders</T>
          {d.orders.map((o) => (
            <View key={o.label} style={{ padding: 12, borderRadius: 14, backgroundColor: t.soft }}>
              <T w="bold"><T w="black" color={o.side === "LONG" ? t.gain : t.loss}>{o.side}</T>{` ${NAME[o.asset]} · limit ${price(o.price, o.asset)}`}</T>
              <T size={12} color={t.body}>{`Stop ${price(o.stop, o.asset)} · size ${o.qty.toFixed(4)} · risk ${usd(o.risk_usdt)} USDT`}</T>
              <T size={12} w="bold" color={o.expires - now < 900 ? t.loss : t.body}>{o.expires - now > 0 ? `Valid ${dur(o.expires - now)} · cancel if not filled` : "Expired · cancel this order"}</T>
            </View>
          ))}
        </Card>
      )}
      <Card style={{ overflow: "hidden" }}>
        {d.positions.map((p, i) => (
          <View key={p.label}>
            <PositionCard p={p} i={i} />
            <View style={{ paddingHorizontal: 16, paddingBottom: 14, marginTop: -6 }}><HoldGuide p={p} /></View>
          </View>
        ))}
        {!d.positions.length && <T color={t.muted} style={{ padding: 20, textAlign: "center" }}>No open positions.</T>}
      </Card>
    </ScrollView>
  );
}
