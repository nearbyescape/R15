import { useMemo } from "react";
import { useWindowDimensions, View } from "react-native";
import Animated, { FadeIn } from "react-native-reanimated";
import Svg, { ClipPath, Defs, G, Line, Path, Polygon, Rect, Text as SvgText } from "react-native-svg";
import { price } from "../format";
import { clipLine, Interval, IV_SECONDS } from "../liveCandles";
import type { Candle, ChartData } from "../types";
import { font, useTheme } from "../theme";

const axis = (v: number, asset: string) => (v >= 1000 ? Math.round(v).toLocaleString("en-US") : price(v, asset));

/** Live candles with the engine's 4h overlays: EMA200, 20/100-bar channels, stops, pending orders, trades. */
export function CandleChart({ asset, candles, data, interval, bars = 70, height = 300 }:
  { asset: string; candles: Candle[]; data?: ChartData; interval: Interval; bars?: number; height?: number }) {
  const t = useTheme();
  const { width: sw } = useWindowDimensions();
  const W = sw - 32, H = height, PAD_R = 56, PAD_T = 10, PAD_B = 18;
  const view = useMemo(() => candles.slice(-bars), [candles, bars]);
  if (!view.length) return null;
  const t0 = view[0].time, t1 = view[view.length - 1].time, iv = IV_SECONDS[interval];
  const sel = (p?: { time: number; value: number }[]) => (p ? clipLine(p, t0, t1) : []);
  const ema = sel(data?.ema200), u20 = sel(data?.upper20), l20 = sel(data?.lower20), u100 = sel(data?.upper100), l100 = sel(data?.lower100);
  const positions = data?.positions ?? [], orders = data?.orders ?? [];
  const levels = [...positions.map((p) => p.stop), ...orders.map((o) => o.price)];
  // on 1m/15m/1h the scale follows the candles, so far-away 4h levels can't flatten them (they're clipped)
  const all = interval === "4h" ? [...view.flatMap((c) => [c.high, c.low]), ...ema.map((p) => p.value), ...levels]
    : view.flatMap((c) => [c.high, c.low]);
  const lo = Math.min(...all), hi = Math.max(...all), span = hi - lo || 1;
  const step = (W - PAD_R) / view.length, cw = Math.max(2, step * 0.62);
  const x = (time: number) => (Math.min(Math.max((time - t0) / iv, 0), view.length - 1)) * step + step / 2;   // by time, so 4h lines sit right on 1m bars
  const y = (v: number) => PAD_T + (1 - (v - lo) / span) * (H - PAD_T - PAD_B);
  // 4h levels are steps on shorter timeframes: hold each value until the next one
  const path = (p: { time: number; value: number }[]) => p.map((q, i) => {
    const px = x(q.time).toFixed(1), py = y(q.value).toFixed(1);
    return i === 0 ? `M${px},${py}` : interval === "4h" ? `L${px},${py}` : `H${px} V${py}`;
  }).join(" ");
  const lastClose = view[view.length - 1].close;
  const ticksY = [0, 0.25, 0.5, 0.75, 1].map((f) => lo + f * span);
  const markers = (data?.markers ?? []).filter((m) => m.time >= t0 && m.time <= t1).map((m) => ({ ...m, time: m.time - (m.time % iv) }));
  return (
    <Animated.View entering={FadeIn.duration(400)}>
      <Svg width={W} height={H}>
        <Defs><ClipPath id="plot"><Rect x={0} y={0} width={W - PAD_R} height={H} /></ClipPath></Defs>
        {ticksY.map((v, i) => (
          <G key={i}>
            <Line x1={0} x2={W - PAD_R} y1={y(v)} y2={y(v)} stroke={t.line} strokeWidth={1} />
            <SvgText x={W - PAD_R + 6} y={y(v) + 4} fill={t.muted} fontSize={10} fontFamily={font.semibold}>{axis(v, asset)}</SvgText>
          </G>
        ))}
        <G clipPath="url(#plot)">
        <Path d={path(u100)} stroke={t.muted} strokeWidth={1} strokeDasharray="2,3" fill="none" />
        <Path d={path(l100)} stroke={t.muted} strokeWidth={1} strokeDasharray="2,3" fill="none" />
        <Path d={path(u20)} stroke={t.limeDeep} strokeWidth={1} strokeDasharray="4,3" fill="none" />
        <Path d={path(l20)} stroke={t.limeDeep} strokeWidth={1} strokeDasharray="4,3" fill="none" />
        <Path d={path(ema)} stroke={t.info} strokeWidth={2} fill="none" />
        {view.map((c, i) => {
          const up = c.close >= c.open, col = up ? t.gain : t.loss, cx = i * step + step / 2;
          return (
            <G key={c.time}>
              <Line x1={cx} x2={cx} y1={y(c.high)} y2={y(c.low)} stroke={col} strokeWidth={1} />
              <Rect x={cx - cw / 2} y={y(Math.max(c.open, c.close))} width={cw} height={Math.max(1, Math.abs(y(c.open) - y(c.close)))} fill={col} rx={1} />
            </G>
          );
        })}
        {positions.map((p) => (
          <G key={p.label}>
            <Line x1={0} x2={W - PAD_R} y1={y(p.stop)} y2={y(p.stop)} stroke={t.loss} strokeWidth={1} strokeDasharray="5,4" />
            <SvgText x={4} y={y(p.stop) - 4} fill={t.loss} fontSize={9} fontFamily={font.bold}>{`${p.side[0]}${p.sleeve} stop`}</SvgText>
          </G>
        ))}
        {orders.map((o) => <Line key={o.label} x1={0} x2={W - PAD_R} y1={y(o.price)} y2={y(o.price)} stroke={t.limeDeep} strokeWidth={2} />)}
        {markers.map((m, i) => {
          const mx = x(m.time), my = y(m.price);
          if (m.kind === "entry") {
            const d = m.side > 0 ? 1 : -1, by = my + d * 10;
            return <Polygon key={i} points={`${mx},${by - d * 6} ${mx - 4},${by} ${mx + 4},${by}`} fill={t.info} />;
          }
          return <Rect key={i} x={mx - 3} y={my - 3} width={6} height={6} rx={3} fill={(m.r ?? 0) >= 0 ? t.gain : t.loss} />;
        })}
        </G>
        {[...positions.map((p) => ({ k: p.label, v: p.stop, c: t.loss, l: `${p.side[0]}${p.sleeve} stop` })),
          ...orders.map((o) => ({ k: o.label, v: o.price, c: t.limeDeep, l: `${o.side} limit` }))]
          .filter((e) => e.v > hi || e.v < lo).slice(0, 3).map((e, i) => {             // off-screen levels: show where they are
            const above = e.v > hi, yy = above ? PAD_T + 10 + i * 12 : H - PAD_B - 4 - i * 12;
            return <SvgText key={e.k} x={4} y={yy} fill={e.c} fontSize={9} fontFamily={font.bold}>{`${above ? "▲" : "▼"} ${e.l} ${axis(e.v, asset)}`}</SvgText>;
          })}
        <Line x1={0} x2={W - PAD_R} y1={y(lastClose)} y2={y(lastClose)} stroke={t.ink} strokeWidth={1} strokeDasharray="1,3" />
        <Rect x={W - PAD_R + 1} y={y(lastClose) - 9} width={PAD_R - 2} height={18} rx={5} fill={t.ink} />
        <SvgText x={W - PAD_R + 5} y={y(lastClose) + 4} fill={t.card} fontSize={10} fontFamily={font.bold}>{axis(lastClose, asset)}</SvgText>
      </Svg>
      <View style={{ height: 2 }} />
    </Animated.View>
  );
}
