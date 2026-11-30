import { useEffect, useState } from "react";
import { useWindowDimensions, View } from "react-native";
import Svg, { Defs, G, Line, LinearGradient, Path, Rect, Stop, Text as SvgText } from "react-native-svg";
import { price } from "../format";
import { msClock, TradeBuffer } from "../liveCandles";
import { font, useTheme } from "../theme";
import type { ChartData } from "../types";
import { T } from "./ui";

/** Every trade as it happens (step line, one slot per trade), redrawn about 12 times a second. */
export function TickChart({ asset, buf, data, height = 300, count = 240 }:
  { asset: string; buf?: TradeBuffer; data?: ChartData; height?: number; count?: number }) {
  const t = useTheme();
  const { width: sw } = useWindowDimensions();
  const [, setFrame] = useState(0);
  useEffect(() => { const i = setInterval(() => setFrame((f) => f + 1), 80); return () => clearInterval(i); }, []);
  const pts = (buf?.pts ?? []).slice(-count);
  if (pts.length < 2) {
    return <View style={{ height, borderRadius: 16, backgroundColor: t.soft, alignItems: "center", justifyContent: "center" }}>
      <T size={13} w="semibold" color={t.muted}>Waiting for the next trade…</T></View>;
  }
  const W = sw - 32, H = height, PAD_R = 56, PAD_T = 10, PAD_B = 20;
  const ps = pts.map((p) => p.p);
  let lo = Math.min(...ps), hi = Math.max(...ps);
  const pad = (hi - lo) * 0.12 || hi * 0.0005; lo -= pad; hi += pad;
  const x = (i: number) => (i / (count - 1)) * (W - PAD_R - 8);
  const y = (v: number) => PAD_T + (1 - (v - lo) / (hi - lo)) * (H - PAD_T - PAD_B);
  let d = `M${x(0).toFixed(1)},${y(pts[0].p).toFixed(1)}`;
  for (let i = 1; i < pts.length; i++) d += ` H${x(i).toFixed(1)} V${y(pts[i].p).toFixed(1)}`;
  const last = pts[pts.length - 1], lx = x(pts.length - 1), ly = y(last.p);
  const area = `${d} V${H - PAD_B} H0 Z`;
  const grid = [0, 0.25, 0.5, 0.75, 1].map((f) => lo + f * (hi - lo));
  const levels = [...(data?.positions ?? []).map((p) => ({ k: p.label, v: p.stop, c: t.loss, l: `${p.side[0]}${p.sleeve} stop` })),
    ...(data?.orders ?? []).map((o) => ({ k: o.label, v: o.price, c: t.limeDeep, l: `${o.side} limit` }))];
  const up = last.p >= pts[0].p;
  return (
    <View>
      <Svg width={W} height={H}>
        <Defs>
          <LinearGradient id="tickFill" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor={t.lime} stopOpacity={0.45} /><Stop offset="1" stopColor={t.lime} stopOpacity={0.02} />
          </LinearGradient>
        </Defs>
        {grid.map((v, i) => (
          <G key={i}>
            <Line x1={0} x2={W - PAD_R} y1={y(v)} y2={y(v)} stroke={t.line} strokeWidth={1} />
            <SvgText x={W - PAD_R + 6} y={y(v) + 4} fill={t.muted} fontSize={10} fontFamily={font.semibold}>{v >= 1000 ? Math.round(v).toLocaleString("en-US") : price(v, asset)}</SvgText>
          </G>
        ))}
        <Path d={area} fill="url(#tickFill)" />
        <Path d={d} stroke={t.ink} strokeWidth={1.6} fill="none" />
        {levels.map((e, i) => e.v >= lo && e.v <= hi
          ? <G key={e.k}><Line x1={0} x2={W - PAD_R} y1={y(e.v)} y2={y(e.v)} stroke={e.c} strokeWidth={1} strokeDasharray="5,4" />
              <SvgText x={4} y={y(e.v) - 4} fill={e.c} fontSize={9} fontFamily={font.bold}>{e.l}</SvgText></G>
          : <SvgText key={e.k} x={4} y={e.v > hi ? PAD_T + 10 + i * 12 : H - PAD_B - 4 - i * 12} fill={e.c} fontSize={9} fontFamily={font.bold}>
              {`${e.v > hi ? "▲" : "▼"} ${e.l} ${price(e.v, asset)}`}</SvgText>)}
        <Line x1={lx} x2={W - PAD_R} y1={ly} y2={ly} stroke={t.ink} strokeWidth={1} strokeDasharray="1,3" />
        <Rect x={lx - 4} y={ly - 4} width={8} height={8} rx={4} fill={up ? t.gain : t.loss} />
        <Rect x={W - PAD_R + 1} y={ly - 9} width={PAD_R - 2} height={18} rx={5} fill={t.ink} />
        <SvgText x={W - PAD_R + 5} y={ly + 4} fill={t.card} fontSize={10} fontFamily={font.bold}>{last.p >= 1000 ? Math.round(last.p).toLocaleString("en-US") : price(last.p, asset)}</SvgText>
        <SvgText x={0} y={H - 4} fill={t.muted} fontSize={10} fontFamily={font.semibold}>{msClock(pts[0].t)}</SvgText>
        <SvgText x={W - PAD_R - 4} y={H - 4} fill={t.muted} fontSize={10} fontFamily={font.semibold} textAnchor="end">{msClock(last.t)}</SvgText>
      </Svg>
      <T size={11} color={t.muted}>{`Last ${pts.length} trades · newest ${msClock(last.t)} · ${last.q} ${asset}`}</T>
    </View>
  );
}
