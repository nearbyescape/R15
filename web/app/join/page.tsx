"use client";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import { AuthShell, field, label } from "@/components/AuthShell";
import { Captcha, CaptchaHandle } from "@/components/Captcha";
import { send } from "@/lib/api";

export default function JoinPage() {
  const [inv, setInv] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const cap = useRef<CaptchaHandle>(null);
  useEffect(() => { const c = new URLSearchParams(window.location.search).get("code"); if (c) setInv(c); }, []);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setError("");
    if (password !== password2) { setError("Passwords don't match."); return; }
    setBusy(true);
    try {
      await send("/api/auth/join", "POST", { code: inv, username, password, captcha_id: cap.current?.id, captcha: code });
      setDone(true);
    } catch (err) { setError((err as Error).message); cap.current?.refresh(); } finally { setBusy(false); }
  };
  if (done) return (
    <AuthShell title="You're in" subtitle="Your account is ready">
      <a href="/login/" className="pill block w-full bg-[#121319] py-4 text-center text-[15px] font-extrabold text-white">Go to sign in</a>
    </AuthShell>
  );
  return (
    <AuthShell title="Join with invite" subtitle="Create your account with the code you were given">
      <form onSubmit={submit} className="space-y-4">
        <div><label className={label}>Invite code</label><input value={inv} onChange={(e) => setInv(e.target.value.toUpperCase())} placeholder="KX-XXXX-XXXX-XXXX" required className={field + " tracking-wider"} /></div>
        <div><label className={label}>Choose a user ID</label><input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required className={field} /></div>
        <div><label className={label}>Password (8+ characters)</label><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required minLength={8} className={field} /></div>
        <div><label className={label}>Repeat password</label><input type="password" value={password2} onChange={(e) => setPassword2(e.target.value)} autoComplete="new-password" required className={field} /></div>
        <Captcha ref={cap} value={code} onChange={setCode} />
        <AnimatePresence>{error && <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="rounded-2xl bg-loss-soft px-4 py-3 text-sm font-semibold text-loss" role="alert">{error}</motion.p>}</AnimatePresence>
        <motion.button whileTap={{ scale: 0.97 }} disabled={busy} className="pill w-full bg-[#121319] py-4 text-[15px] font-extrabold text-white disabled:opacity-60">{busy ? "Creating…" : "Create account"}</motion.button>
        <p className="text-center text-sm text-body">Already have an account? <a href="/login/" className="font-extrabold text-ink underline underline-offset-4">Sign in</a></p>
      </form>
    </AuthShell>
  );
}
