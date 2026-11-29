import Svg, { Defs, LinearGradient, Path, Stop } from "react-native-svg";
import { useTheme } from "../theme";

export function Sparkline({ data, up, w = 110, h = 40 }: { data: number[]; up: boolean; w?: number; h?: number }) {
  const t = useTheme();
  if (data.length < 2) return null;
  const min = Math.min(...data), max = Math.max(...data), span = max - min || 1;
  const pts = data.map((v, i) => [(i / (data.length - 1)) * w, h - 3 - ((v - min) / span) * (h - 6)]);
  const d = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const c = up ? t.gain : t.loss;
  return (
    <Svg width={w} height={h}>
      <Defs><LinearGradient id="g" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={c} stopOpacity={0.25} /><Stop offset="1" stopColor={c} stopOpacity={0} /></LinearGradient></Defs>
      <Path d={`${d} L${w},${h} L0,${h} Z`} fill="url(#g)" />
      <Path d={d} stroke={c} strokeWidth={2} fill="none" strokeLinejoin="round" strokeLinecap="round" />
    </Svg>
  );
}
