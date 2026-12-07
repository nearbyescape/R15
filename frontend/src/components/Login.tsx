import { useMutation, useQuery } from "@tanstack/react-query";
import { RotateCw } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { api, ApiError } from "@/lib/api";
import { stamp } from "@/lib/format";
import { Logo, Wordmark } from "./bits";

/** The arithmetic security question (a new one on load, after every failed attempt and on request:
 *  each question works once). */
function useCaptcha() {
  return useQuery({ queryKey: ["auth-captcha"], queryFn: api.auth.captcha, staleTime: Infinity, refetchOnWindowFocus: false });
}

function Captcha({ q, answer, setAnswer, renew }: { q: ReturnType<typeof useCaptcha>; answer: string; setAnswer: (v: string) => void; renew: () => void }) {
  return (
    <label className="block">
      <span className="label">Security check</span>
      <div className="mt-1.5 flex items-center gap-2">
        <span className="num flex h-[38px] min-w-[7.5rem] select-none items-center justify-center rounded-md border border-line bg-raised px-3 text-sm font-semibold tracking-wide" aria-live="polite">
          {q.data ? `${q.data.question} =` : q.isError ? "unavailable" : "…"}
        </span>
        <input className="input num" inputMode="numeric" autoComplete="off" placeholder="?" aria-label="Answer" maxLength={4}
          value={answer} onChange={(e) => setAnswer(e.target.value.replace(/[^0-9]/g, ""))} />
        <button type="button" className="btn shrink-0 px-2.5" onClick={renew} title="New question" aria-label="New question">
          <RotateCw size={14} className={q.isFetching ? "animate-spin" : ""} />
        </button>
      </div>
    </label>
  );
}

/** Username, password and the security question; the super admin and members sign in here. */
export function LoginForm({ onSignedIn }: { onSignedIn: () => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [answer, setAnswer] = useState("");
  const captcha = useCaptcha();
  const renew = () => {
    setAnswer("");
    captcha.refetch();
  };
  const login = useMutation({
    mutationFn: () => api.auth.login(username, password, captcha.data?.token ?? "", answer.trim()),
    onSuccess: onSignedIn,
    onError: renew,
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    login.mutate();
  };
  return (
    <form onSubmit={submit} className="space-y-3">
      <label className="block"><span className="label">Username</span><input className="input mt-1.5" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} autoFocus /></label>
      <label className="block"><span className="label">Password</span><input className="input mt-1.5" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      <Captcha q={captcha} answer={answer} setAnswer={setAnswer} renew={renew} />
      {login.error && <p className="text-sm text-short">{(login.error as ApiError).message}</p>}
      <button className="btn btn-primary w-full" disabled={login.isPending || !username || !password || !answer || !captcha.data}>{login.isPending ? "Signing in…" : "Sign in"}</button>
    </form>
  );
}

function AuthShell({ title, sub, children }: { title: string; sub: ReactNode; children: ReactNode }) {
  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-bg px-4 py-10">
      <svg className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.08]" preserveAspectRatio="none" viewBox="0 0 100 40" aria-hidden>
        <path d="M0 30 L8 26 L14 28 L22 18 L30 22 L38 12 L46 16 L54 8 L62 14 L70 6 L78 12 L86 4 L100 10" fill="none" stroke="rgb(var(--accent))" strokeWidth="0.4" />
      </svg>
      <div className="relative w-full max-w-sm">
        <div className="mb-6 flex flex-col items-center gap-3">
          <Logo className="h-12 w-12" />
          <Wordmark className="text-2xl" />
        </div>
        <div className="card p-6">
          <h1 className="font-semibold">{title}</h1>
          <p className="mb-5 mt-0.5 text-xs text-muted">{sub}</p>
          {children}
        </div>
      </div>
    </main>
  );
}

/** The only thing a visitor sees of the private site. */
export function SignInScreen({ onSignedIn }: { onSignedIn: () => void }) {
  return (
    <AuthShell title="Sign in" sub="Members only · new members join by invitation">
      <LoginForm onSignedIn={onSignedIn} />
    </AuthShell>
  );
}

/** /join/<token>: create a member account with a single-use invitation link. */
export function JoinScreen({ token }: { token: string }) {
  const invite = useQuery({ queryKey: ["invite", token], queryFn: () => api.auth.invite(token), retry: false });
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [answer, setAnswer] = useState("");
  const captcha = useCaptcha();
  const renew = () => {
    setAnswer("");
    captcha.refetch();
  };
  const join = useMutation({
    mutationFn: () => api.auth.join({ token, username: username.trim(), password, captcha_token: captcha.data?.token ?? "", captcha_answer: answer.trim() }),
    onSuccess: () => window.location.replace("/"),
    onError: renew,
  });
  if (invite.isPending) return <div className="min-h-screen bg-bg" />;
  if (!invite.data?.valid) {
    return (
      <AuthShell title="Invitation not valid" sub="This link was already used, revoked or has expired.">
        <p className="text-sm text-muted">Each invitation creates one account. Ask the KorouX admin for a new link, or sign in if you already have an account.</p>
        <a href="/" className="btn mt-5 w-full">Go to sign in</a>
      </AuthShell>
    );
  }
  const mismatch = repeat.length > 0 && repeat !== password;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!mismatch) join.mutate();
  };
  return (
    <AuthShell title="Create your account" sub={<>Your personal invitation · valid until {stamp(invite.data.expires_at ?? "")}</>}>
      <form onSubmit={submit} className="space-y-3">
        <label className="block">
          <span className="label">Username</span>
          <input className="input mt-1.5" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value.toLowerCase())} autoFocus />
          <span className="mt-1 block text-2xs text-faint">3–32 letters, digits, dot, dash or underscore</span>
        </label>
        <label className="block">
          <span className="label">Password</span>
          <input className="input mt-1.5" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <span className="mt-1 block text-2xs text-faint">At least 10 characters</span>
        </label>
        <label className="block">
          <span className="label">Repeat password</span>
          <input className="input mt-1.5" type="password" autoComplete="new-password" value={repeat} onChange={(e) => setRepeat(e.target.value)} />
          {mismatch && <span className="mt-1 block text-2xs text-short">The passwords do not match</span>}
        </label>
        <Captcha q={captcha} answer={answer} setAnswer={setAnswer} renew={renew} />
        {join.error && <p className="text-sm text-short">{(join.error as ApiError).message}</p>}
        <button className="btn btn-primary w-full" disabled={join.isPending || !username || password.length < 10 || mismatch || !repeat || !answer || !captcha.data}>
          {join.isPending ? "Creating…" : "Create account"}
        </button>
        <p className="text-center text-2xs text-faint">This link works once: it stops working as soon as your account exists.</p>
      </form>
    </AuthShell>
  );
}
