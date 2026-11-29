"use client";
import { motion } from "framer-motion";
import { RefreshCw } from "lucide-react";
import { forwardRef, useCallback, useEffect, useImperativeHandle, useState } from "react";
import { get } from "@/lib/api";

export interface CaptchaHandle { refresh: () => void; id: string }

/** Self-hosted captcha: an SVG drawn by the KorouX server; no third-party service involved. */
export const Captcha = forwardRef<CaptchaHandle, { value: string; onChange: (v: string) => void }>(function Captcha({ value, onChange }, ref) {
  const [cap, setCap] = useState<{ id: string; image: string } | null>(null);
  const [spin, setSpin] = useState(0);
  const refresh = useCallback(() => {
    setSpin((s) => s + 1); onChange("");
    get<{ id: string; image: string }>("/api/auth/captcha").then(setCap).catch(() => setCap(null));
  }, [onChange]);
  useEffect(() => { refresh(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useImperativeHandle(ref, () => ({ refresh, id: cap?.id ?? "" }), [refresh, cap]);
  return (
    <div>
      <label className="text-xs font-bold uppercase tracking-wider text-muted">Security check</label>
      <div className="mt-2 flex items-center gap-2">
        <motion.div key={cap?.id} initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }}
          className="h-16 w-[200px] overflow-hidden rounded-2xl border border-line bg-soft">
          {cap && <img src={cap.image} alt="Security characters to type" width={200} height={64} draggable={false} className="select-none" />}
        </motion.div>
        <button type="button" onClick={refresh} aria-label="New captcha" className="grid h-11 w-11 place-items-center rounded-full bg-soft transition hover:bg-line">
          <motion.span animate={{ rotate: spin * 360 }} transition={{ duration: 0.5 }}><RefreshCw size={17} /></motion.span>
        </button>
      </div>
      <input value={value} onChange={(e) => onChange(e.target.value.toUpperCase().slice(0, 5))} placeholder="Type the 5 characters"
        autoComplete="off" spellCheck={false} className="mt-2 w-full rounded-2xl border border-line bg-soft px-4 py-3 font-extrabold tracking-[0.3em] outline-none transition focus:border-ink" />
    </div>
  );
});
