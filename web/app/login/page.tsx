"use client";
import { AnimatePresence, motion } from "framer-motion";
import { Check, Eye, EyeOff, LogIn } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { AuthShell, field, label } from "@/components/AuthShell";
import { Captcha, CaptchaHandle } from "@/components/Captcha";
import { get, send } from "@/lib/api";

export default function LoginPage() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [code, setCode] = useState("");
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const cap = useRef<CaptchaHandle>(null);

  useEffect(() => { get("/api/auth/me").then(() => window.location.replace("/")).catch(() => undefined); }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ready) return;
    setBusy(true); setError("");
    try {
      await send("/api/auth/login", "POST", { username, password, captcha_id: cap.current?.id, captcha: code, ready });
      window.location.replace("/");
    } catch (err) {
      setError((err as Error).message); cap.current?.refresh();
    } finally { setBusy(false); }
  };

  return (
    <AuthShell title="Welcome back" subtitle="Sign in to your private trading desk">
      <form onSubmit={submit} className="space-y-4">
        <div>
          <label className={label} htmlFor="u">User ID</label>
          <input id="u" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required className={field} />
        </div>
        <div>
          <label className={label} htmlFor="p">Password</label>
          <div className="relative">
            <input id="p" type={show ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required className={field + " pr-12"} />
            <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Hide password" : "Show password"} className="absolute right-3 top-1/2 mt-1 -translate-y-1/2 text-muted">
              {show ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </div>
        <Captcha ref={cap} value={code} onChange={setCode} />

        <button type="button" role="checkbox" aria-checked={ready} onClick={() => setReady((r) => !r)}
          className={`flex w-full items-center gap-3 rounded-2xl border p-4 text-left transition ${ready ? "border-transparent bg-[#121319] text-white" : "border-line hover:border-body"}`}>
          <motion.span animate={{ scale: ready ? [1, 1.25, 1] : 1 }} transition={{ duration: 0.3 }}
            className={`grid h-6 w-6 shrink-0 place-items-center rounded-lg border-2 ${ready ? "border-lime bg-lime text-[#121319]" : "border-muted"}`}>
            {ready && <Check size={15} strokeWidth={3.5} />}
          </motion.span>
          <span>
            <span className="block text-[15px] font-extrabold">Are you ready for the trade?</span>
            <span className={`block text-xs ${ready ? "text-white/70" : "text-muted"}`}>I will follow the stops and size every order as shown.</span>
          </span>
        </button>

        <AnimatePresence>
          {error && (
            <motion.p initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}
              className="rounded-2xl bg-loss-soft px-4 py-3 text-sm font-semibold text-loss" role="alert">{error}</motion.p>
          )}
        </AnimatePresence>
        <AnimatePresence>
          {ready && (
            <motion.button key="login" type="submit" disabled={busy || code.length < 5}
              initial={{ opacity: 0, y: 16, scale: 0.94 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 10, scale: 0.96 }}
              transition={{ type: "spring", stiffness: 360, damping: 24 }} whileTap={{ scale: 0.97 }}
              className="pill flex w-full items-center justify-center gap-2 bg-lime py-4 text-[15px] font-extrabold text-[#121319] shadow-card transition disabled:opacity-50">
              <LogIn size={18} /> {busy ? "Signing in…" : "Log in"}
            </motion.button>
          )}
        </AnimatePresence>
        <p className="pt-2 text-center text-sm text-body">Have an invite code? <a href="/join/" className="font-extrabold text-ink underline underline-offset-4">Join with invite</a></p>
      </form>
    </AuthShell>
  );
}
