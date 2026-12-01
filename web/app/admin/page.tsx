"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, Check, Copy, RotateCcw, ShieldCheck, UserPlus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { field, label } from "@/components/AuthShell";
import { GoLiveCard } from "@/components/GoLiveCard";
import { LabCard } from "@/components/LabCard";
import { Logo } from "@/components/Logo";
import { get, send } from "@/lib/api";
import type { Me } from "@/lib/types";

interface U { username: string; role: string; created: number; invited_by: string | null; active: number; equity: number;
  phone_connected?: boolean; phone_seen?: number | null; phone_ack?: { id: number; at: number } | null }
const seen = (ms?: number | null) => {
  if (!ms) return "never connected";
  const s = (Date.now() - ms) / 1000;
  return s < 90 ? "seen just now" : s < 5400 ? `seen ${Math.round(s / 60)} min ago` : s < 172800 ? `seen ${Math.round(s / 3600)} h ago` : `seen ${Math.round(s / 86400)} days ago`;
};
interface Inv { id: string; created_by: string; created: number; expires: number; used_by: string | null; note: string }
const LEVELS = [["standard", "Standard", "1% risk per trade"], ["growth", "Growth", "1.5% risk"], ["aggressive", "Aggressive", "2% risk"]];

export default function Admin() {
  const [me, setMe] = useState<Me | null>(null);
  const [users, setUsers] = useState<U[]>([]);
  const [invites, setInvites] = useState<Inv[]>([]);
  const [note, setNote] = useState("");
  const [days, setDays] = useState(7);
  const [fresh, setFresh] = useState<{ code: string; expires: number } | null>(null);
  const [copied, setCopied] = useState("");
  const [nu, setNu] = useState({ username: "", password: "" });
  const [msg, setMsg] = useState("");
  const [level, setLevel] = useState("standard");
  const [events, setEvents] = useState<{ ts: number; stage: string; message: string }[]>([]);
  const [book, setBook] = useState<{ positions: number; orders: number; since?: number; last?: { at: number; by: string } | null }>({ positions: 0, orders: 0 });
  const [confirm, setConfirm] = useState("");
  const [resetting, setResetting] = useState(false);
  const [resetMsg, setResetMsg] = useState("");
  const load = useCallback(async () => {
    const m = await get<Me>("/api/auth/me");
    if (m.role !== "super_admin") { window.location.replace("/"); return; }
    setMe(m);
    const [u, i, ov, ev] = await Promise.all([get<U[]>("/api/admin/users"), get<Inv[]>("/api/admin/invites"), get<any>("/api/overview"),
      get<{ ts: number; stage: string; message: string }[]>("/api/admin/activity?limit=100")]);
    setUsers(u); setInvites(i); setLevel(ov.settings?.risk_level ?? "standard"); setEvents(ev.slice().reverse());
    setBook({ positions: ov.positions ?? 0, orders: ov.orders ?? 0, since: ov.paper_start, last: ov.fresh_start });
  }, []);
  useEffect(() => { load().catch(() => undefined); }, [load]);
  const copy = (text: string, key: string) => { navigator.clipboard?.writeText(text).catch(() => undefined); setCopied(key); setTimeout(() => setCopied(""), 1500); };
  const invite = async () => { setFresh(await send("/api/admin/invites", "POST", { days, note })); setNote(""); load(); };
  const addUser = async () => {
    setMsg("");
    try { await send("/api/admin/users", "POST", nu); setNu({ username: "", password: "" }); setMsg("User created."); load(); }
    catch (e) { setMsg((e as Error).message); }
  };
  const toggle = async (u: U) => { await send(`/api/admin/users/${u.username}`, "PUT", { active: !u.active }); load(); };
  const freshStart = async () => {
    setResetting(true); setResetMsg("");
    try {
      const r = await send<{ closed_positions: number; cancelled_orders: number; cleared_signals: number; new_orders: number }>(
        "/api/admin/fresh-start", "POST", { confirm });
      setResetMsg(`Done: ${r.closed_positions} open trades and ${r.cancelled_orders} orders removed, ${r.cleared_signals} old signals cleared.` +
        (r.new_orders ? ` ${r.new_orders} new order${r.new_orders > 1 ? "s" : ""} from the latest bar.` : " Waiting for the next breakout."));
      setConfirm(""); load();
    } catch (e) { setResetMsg((e as Error).message); }
    setResetting(false);
  };
  const saveLevel = async (l: string) => { setLevel(l); await send("/api/settings", "PUT", { risk_level: l }); };
  if (!me) return <div className="grid min-h-screen place-items-center"><div className="h-10 w-40 rounded-full skeleton" /></div>;
  const joinLink = fresh ? `${window.location.origin}/join/?code=${fresh.code}` : "";
  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:px-6">
      <header className="flex items-center justify-between">
        <a href="/" className="flex items-center gap-3"><ArrowLeft size={18} /><Logo height={26} /></a>
        <span className="pill flex items-center gap-1.5 bg-[#121319] px-3 py-1.5 text-xs font-extrabold text-lime"><ShieldCheck size={14} />Super admin · {me.username}</span>
      </header>

      <GoLiveCard />

      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="card p-6">
        <h2 className="text-xl font-extrabold">Invite someone</h2>
        <p className="text-sm text-body">Each code works once. Share it privately; it expires automatically.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_140px_auto]">
          <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note, e.g. who it's for" className={field + " mt-0"} />
          <select value={days} onChange={(e) => setDays(+e.target.value)} className={field + " mt-0"}>{[1, 3, 7, 14, 30].map((d) => <option key={d} value={d}>{d} day{d > 1 ? "s" : ""}</option>)}</select>
          <button onClick={invite} className="pill bg-[#121319] px-6 py-3 text-sm font-extrabold text-white">Create invite</button>
        </div>
        <AnimatePresence>
          {fresh && (
            <motion.div initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} className="mt-4 rounded-2xl bg-lime/40 p-4">
              <div className="text-xs font-bold uppercase tracking-wider text-[#121319]/70">New invite code</div>
              <div className="mt-1 flex flex-wrap items-center gap-3">
                <span className="text-2xl font-extrabold tracking-wider">{fresh.code}</span>
                <button onClick={() => copy(fresh.code, "code")} className="pill flex items-center gap-1 bg-[#121319] px-3 py-1.5 text-xs font-bold text-white">{copied === "code" ? <Check size={13} /> : <Copy size={13} />} Code</button>
                <button onClick={() => copy(joinLink, "link")} className="pill flex items-center gap-1 bg-card px-3 py-1.5 text-xs font-bold">{copied === "link" ? <Check size={13} /> : <Copy size={13} />} Join link</button>
              </div>
              <div className="mt-1 text-xs text-[#121319]/70">Valid until {new Date(fresh.expires * 1000).toLocaleString()}</div>
            </motion.div>
          )}
        </AnimatePresence>
        <table className="mt-5 w-full text-sm">
          <thead><tr className="text-left text-[11px] font-bold uppercase tracking-wider text-muted"><th className="py-2">Note</th><th>Created</th><th>Expires</th><th>Status</th></tr></thead>
          <tbody>{invites.map((i) => (
            <tr key={i.id + i.created} className="border-t border-line"><td className="py-2.5">{i.note || "—"}</td><td>{new Date(i.created * 1000).toLocaleDateString()}</td><td>{new Date(i.expires * 1000).toLocaleDateString()}</td>
              <td>{i.used_by ? <span className="font-bold text-gain">Used by {i.used_by}</span> : i.expires * 1000 < Date.now() ? <span className="text-muted">Expired</span> : <span className="font-bold">Open</span>}</td></tr>
          ))}</tbody>
        </table>
      </motion.section>

      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }} className="card p-6">
        <h2 className="text-xl font-extrabold">Users</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto]">
          <div><label className={label}>User ID</label><input value={nu.username} onChange={(e) => setNu({ ...nu, username: e.target.value })} className={field} /></div>
          <div><label className={label}>Temporary password</label><input type="password" value={nu.password} onChange={(e) => setNu({ ...nu, password: e.target.value })} className={field} /></div>
          <button onClick={addUser} className="pill mt-auto flex items-center justify-center gap-2 bg-[#121319] px-6 py-3 text-sm font-extrabold text-white"><UserPlus size={16} />Add user</button>
        </div>
        {msg && <p className="mt-2 text-sm font-semibold text-body">{msg}</p>}
        <table className="mt-5 w-full text-sm">
          <thead><tr className="text-left text-[11px] font-bold uppercase tracking-wider text-muted"><th className="py-2">User</th><th>Role</th><th>Invited by</th><th>Capital</th><th>Phone alerts</th><th /></tr></thead>
          <tbody>{users.map((u) => (
            <tr key={u.username} className="border-t border-line">
              <td className="py-2.5 font-extrabold">{u.username}</td><td>{u.role === "super_admin" ? "Super admin" : "Invited user"}</td><td>{u.invited_by ?? "—"}</td>
              <td className="num">{u.equity.toLocaleString()} USDT</td>
              <td>{u.phone_connected ? <span className="font-bold text-gain">● connected{u.phone_ack?.id ? <span className="ml-1 font-semibold text-muted">· confirmed #{u.phone_ack.id}</span> : null}</span>
                : <span className="text-muted" title="The phone's alert link reconnects within 15 minutes of waking">○ {seen(u.phone_seen)}</span>}</td>
              <td className="text-right">{u.role !== "super_admin" && (
                <button onClick={() => toggle(u)} className={`pill px-3 py-1.5 text-xs font-bold ${u.active ? "bg-loss-soft text-loss" : "bg-gain-soft text-gain"}`}>{u.active ? "Disable" : "Enable"}</button>)}</td>
            </tr>
          ))}</tbody>
        </table>
      </motion.section>

      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="card p-6">
        <h2 className="text-xl font-extrabold">Platform risk level</h2>
        <p className="text-sm text-body">Applies to everyone's signals. Each user sets their own capital.</p>
        <div className="mt-4 grid grid-cols-3 gap-2">{LEVELS.map(([k, t, d]) => (
          <button key={k} onClick={() => saveLevel(k)} className={`rounded-2xl border p-4 text-left transition ${level === k ? "border-transparent bg-[#121319] text-white" : "border-line hover:border-body"}`}>
            <div className="font-extrabold">{t}</div><div className={`text-xs ${level === k ? "text-lime" : "text-muted"}`}>{d}</div></button>))}
        </div>
      </motion.section>
      <LabCard />

      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.12 }} className="card border border-loss/30 p-6">
        <div className="flex items-center gap-2"><RotateCcw size={18} className="text-loss" /><h2 className="text-xl font-extrabold">Fresh start</h2></div>
        <p className="mt-1 text-sm text-body">
          Removes all <b>{book.positions}</b> open trades and <b>{book.orders}</b> pending orders, clears the signal feed and restarts the paper
          account from the latest 4h bar. From then on, trades open only on new breakouts you can act on. Your exchange positions are not touched.
        </p>
        <p className="mt-1 text-xs text-muted">
          Paper account since {book.since ? new Date(book.since * 1000).toLocaleString() : "—"}
          {book.last ? ` · last fresh start ${new Date(book.last.at).toLocaleString()} by ${book.last.by}` : ""}
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_auto]">
          <input value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder='Type "FRESH START" to confirm' className={field + " mt-0"} />
          <button onClick={freshStart} disabled={confirm.trim().toUpperCase() !== "FRESH START" || resetting}
            className="pill flex items-center justify-center gap-2 bg-loss px-6 py-3 text-sm font-extrabold text-white transition disabled:opacity-40">
            <RotateCcw size={16} className={resetting ? "animate-spin" : ""} />{resetting ? "Starting fresh…" : "Fresh start"}
          </button>
        </div>
        {resetMsg && <p className="mt-2 text-sm font-semibold text-body">{resetMsg}</p>}
      </motion.section>

      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }} className="card p-6">
        <h2 className="text-xl font-extrabold">Sign-ins and admin events</h2>
        <p className="text-sm text-body">Private to the super admin; other users never see this.</p>
        <ul className="scroll-thin mt-4 max-h-80 space-y-1.5 overflow-y-auto text-sm">
          {events.map((e, k) => (
            <li key={k} className="flex gap-3 rounded-xl px-2 py-1.5 hover:bg-soft">
              <span className="num shrink-0 text-xs text-muted">{new Date(e.ts).toLocaleString()}</span>
              <span className="pill h-fit shrink-0 bg-soft px-2 py-0.5 text-[11px] font-bold text-body">{e.stage}</span>
              <span>{e.message}</span>
            </li>
          ))}
          {!events.length && <li className="text-muted">Nothing yet.</li>}
        </ul>
      </motion.section>
    </main>
  );
}
