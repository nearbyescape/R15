"use client";
import { animate, motion, useMotionValue, useTransform } from "framer-motion";
import { useEffect, useRef, useState } from "react";

/** Number that glides to its new value and flashes green/red on change. */
export function AnimatedNumber({ value, format, className = "", flash = true }:
  { value: number; format: (v: number) => string; className?: string; flash?: boolean }) {
  const mv = useMotionValue(value);
  const text = useTransform(mv, (v) => format(v));
  const prev = useRef(value);
  const [dir, setDir] = useState(0);
  useEffect(() => {
    const d = value > prev.current ? 1 : value < prev.current ? -1 : 0;
    prev.current = value;
    const c = animate(mv, value, { duration: 0.35, ease: "easeOut" });
    let t: ReturnType<typeof setTimeout> | undefined;
    if (d && flash) { setDir(d); t = setTimeout(() => setDir(0), 450); }
    return () => { c.stop(); if (t) clearTimeout(t); };
  }, [value, mv, flash]);
  return (
    <motion.span className={`num rounded-md px-0.5 transition-colors duration-300 ${dir > 0 ? "text-gain bg-gain-soft" : dir < 0 ? "text-loss bg-loss-soft" : ""} ${className}`}>
      {text}
    </motion.span>
  );
}
