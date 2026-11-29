"use client";
import { motion, type Variants } from "framer-motion";

const DRAW = { hidden: { pathLength: 0 }, show: { pathLength: 1 } } as unknown as Variants;

export function Sparkline({ data, up, w = 140, h = 44 }: { data: number[]; up: boolean; w?: number; h?: number }) {
  if (data.length < 2) return <div style={{ width: w, height: h }} />;
  const min = Math.min(...data), max = Math.max(...data), span = max - min || 1;
  const pts = data.map((v, i) => [(i / (data.length - 1)) * w, h - 4 - ((v - min) / span) * (h - 8)]);
  const d = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const color = up ? "rgb(var(--gain))" : "rgb(var(--loss))";
  const id = `g${Math.round(min * 1000)}${data.length}${up}`;
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.22" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <motion.path d={`${d} L${w},${h} L0,${h} Z`} fill={`url(#${id})`} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.8 }} />
      <motion.path d={d} fill="none" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"
        variants={DRAW} initial="hidden" animate="show" transition={{ duration: 1.2, ease: "easeInOut" }} />
    </svg>
  );
}
