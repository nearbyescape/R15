"use client";
import { motion } from "framer-motion";
import { PRODUCT } from "@/lib/config";

/** The KorouX wordmark (black on light, white on dark). `onDark` forces the white version. */
export function Logo({ height = 28, onDark = false }: { height?: number; onDark?: boolean }) {
  const w = Math.round(height * 5.1);
  return (
    <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }} style={{ height, width: w }} className="relative shrink-0">
      {onDark ? (
        <img src="/logo-white.png" alt={PRODUCT} style={{ height, width: "auto" }} />
      ) : (
        <>
          <img src="/logo-black.png" alt={PRODUCT} className="logo-light" style={{ height, width: "auto" }} />
          <img src="/logo-white.png" alt="" aria-hidden className="logo-dark" style={{ height, width: "auto" }} />
        </>
      )}
    </motion.div>
  );
}
