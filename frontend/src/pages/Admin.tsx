import clsx from "clsx";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, LogOut, Pause, Pin, Play, RefreshCw, Send, ShieldCheck, UserPlus } from "lucide-react";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { ago, duration, num, stamp, tz } from "@/lib/format";
import type { AdminOverview, Invitation, Mode, WatchMeasure } from "@/lib/types";
import { Badge, Card, CardHeader, Dot, Empty, Select, Skeleton } from "@/components/ui";
import { StrategyChip } from "@/components/bits";
import { useMe } from "@/lib/queries";
import { LoginForm } from "@/components/Login";

function Health({ ov }: { ov: AdminOverview }) {
  const e = ov.engine;
  const items: [string, React.ReactNode][] = [
    ["Engine", <span className="inline-flex items-center gap-2"><Dot tone={e.alive ? "long" : "short"} pulse={e.alive} />{e.alive ? "running" : "offline"}{e.heartbeat_age_s !== null ? ` · ${num(e.heartbeat_age_s, 0)}s ago` : ""}</span>],
    ["Data source", `${e.source ?? "—"}${e.simulated ? " (simulated clock)" : ""} · tracking ${e.fine_interval ?? "—"}`],
    ["Engine clock", e.clock ? `${stamp(e.clock, true)} ${tz()}` : "—"],
    ["Last evaluation", ov.last_eval?.candle ? `${stamp(ov.last_eval.candle)} candle · ${ov.last_eval.skipped ? "skipped" : `${ov.last_eval.signals ?? 0} signal(s)`}` : "—"],
    ["Model", e.model ? `${e.model} · threshold ${num(e.model_threshold ?? null, 3)}` : "not loaded"],
    ["Uptime", e.uptime_s ? duration(e.uptime_s) : "—"],
    ["Version", e.version ?? "—"],
    ["Search indexing", ov.config.search_indexing ? "allowed" : "blocked (noindex)"],
  ];
  return (
    <Card>
      <CardHeader title="Engine" hint={`${ov.config.universe.length} markets · default risk ${ov.config.risk_pct}%`} />
      <dl className="divide-y divide-line/60 px-4 sm:px-5">
        {items.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2.5 text-sm"><dt className="text-muted">{k}</dt><dd className="num text-right">{v}</dd></div>)}
      </dl>
    </Card>
  );
}

function Gauge({ value, min, label, fmt, armed }: { value: number | null; min: number; label: string; fmt: (x: number) => string; armed: boolean }) {
  const ok = value === null || value >= min;
  return (
    <div>
      <div className="flex justify-between text-2xs text-muted"><span>{label}</span><span className="num">{value === null ? "—" : fmt(value)} <span className="text-faint">/ min {fmt(min)}</span></span></div>
      <div className="mt-1 h-1.5 rounded-full bg-raised ring-1 ring-line">
        <div className={clsx("h-full rounded-full", !armed ? "bg-faint" : ok ? "bg-long" : "bg-short")} style={{ width: `${value === null ? 0 : Math.min(100, (value / (min * 1.25)) * 100)}%` }} />
      </div>
    </div>
  );
}

function Strategies({ ov }: { ov: AdminOverview }) {
  const qc = useQueryClient();
  const set = useMutation({
    mutationFn: (v: { code: string; mode?: string; resume?: boolean }) => api.admin.setStrategy(v.code, { mode: v.mode, resume: v.resume }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin"] });
      qc.invalidateQueries({ queryKey: ["meta"] });
    },
  });
  return (
    <Card>
      <CardHeader title="Strategies" hint="Live = published · Shadow = generated and tracked, not published · Off = not evaluated" />
      <div className="divide-y divide-line/60">
        {ov.strategies.map((s) => (
          <div key={s.code} className="grid gap-4 px-4 py-4 sm:grid-cols-[1fr_1.3fr_auto] sm:items-center sm:px-5">
            <div className="flex items-center gap-3">
              <StrategyChip code={s.code} full />
              {s.auto_paused ? <Badge tone="warn" title={s.pause_reason ?? ""}>Auto-paused</Badge> : s.mode === "live" ? <Badge tone="long">Live</Badge> : s.mode === "shadow" ? <Badge tone="accent">Shadow</Badge> : <Badge>Off</Badge>}
              <span className="num text-xs text-faint">{s.active} open · {s.closed} closed</span>
            </div>
            <div className="space-y-2">
              <Gauge armed={s.rolling.signals >= s.rolling.window}
                label={s.rolling.signals >= s.rolling.window ? `Win rate, last ${s.rolling.window}` : `Win rate, ${s.rolling.signals}/${s.rolling.window} (kill switch arms at ${s.rolling.window})`}
                value={s.rolling.win_rate} min={s.rolling.min_win_rate} fmt={(x) => `${num(x, 1)}%`} />
              <Gauge armed={s.rolling.signals >= s.rolling.window} label="Profit factor" value={s.rolling.profit_factor} min={s.rolling.min_profit_factor} fmt={(x) => num(x)} />
              {s.auto_paused && <p className="text-xs text-warn">{s.pause_reason}</p>}
            </div>
            <div className="flex items-center gap-2">
              <Select label={`${s.code} mode`} value={s.mode ?? "live"} onChange={(mode) => set.mutate({ code: s.code, mode: mode as Mode })}>
                <option value="live">Live</option>
                <option value="shadow">Shadow</option>
                <option value="off">Off</option>
              </Select>
              {s.auto_paused && <button className="btn" onClick={() => set.mutate({ code: s.code, resume: true })}><Play size={14} /> Resume</button>}
            </div>
          </div>
        ))}
      </div>
      {set.error && <p className="px-5 pb-4 text-sm text-short">{(set.error as Error).message}</p>}
    </Card>
  );
}

function WatchRow({ m }: { m: WatchMeasure }) {
  const lower = m.critical !== null && m.critical < m.watch; // win rate: lower is worse
  const tone = m.level === "critical" ? "short" : m.level === "watch" ? "warn" : "long";
  const scale = lower ? 100 : Math.max(m.critical ?? m.watch, m.watch) * 1.2;
  const fill = m.value === null ? 0 : Math.min(1, m.value / scale);
  const fmt = (x: number) => `${num(x, m.unit === "%" ? 1 : 0)}${m.unit}`;
  return (
    <div className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 py-2.5">
      <div className="text-sm">{m.label}</div>
      <div className="flex items-center gap-2">
        <span className="num text-sm">{m.value === null ? "—" : fmt(m.value)}</span>
        {m.value === null ? <Badge>warming up</Badge> : m.level ? <Badge tone={tone}>{m.level}</Badge> : <Badge tone="long">ok</Badge>}
      </div>
      <div className="col-span-2">
        <div className="h-1.5 rounded-full bg-raised ring-1 ring-line">
          <div className={clsx("h-full rounded-full", m.value === null ? "bg-faint" : { long: "bg-long", warn: "bg-warn", short: "bg-short" }[tone])} style={{ width: `${fill * 100}%` }} />
        </div>
        <div className="num mt-1 text-2xs text-faint">
          {lower ? "alert below" : "alert at"} {fmt(m.watch)}{m.critical !== null ? ` · beyond testing ${lower ? "below" : "at"} ${fmt(m.critical)}` : ""}
        </div>
      </div>
    </div>
  );
}

function RiskGuard({ ov }: { ov: AdminOverview }) {
  const qc = useQueryClient();
  const paused = !!ov.publishing.paused;
  const toggle = useMutation({
    mutationFn: () => api.admin.setPublishing(!paused),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin"] });
      qc.invalidateQueries({ queryKey: ["meta"] });
    },
  });
  const measures = Object.values(ov.risk_watch.measures ?? {});
  return (
    <Card>
      <CardHeader title="Risk guard" hint="Early warnings go to the admin chats once per episode; nothing pauses on its own" />
      <div className="grid gap-6 p-4 sm:p-5 lg:grid-cols-[1fr_1.4fr]">
        <div className={clsx("self-start rounded-xl border p-4", paused ? "border-warn/40 bg-warn/10" : "border-line bg-raised/50")}>
          <div className="label">New signals</div>
          <div className={clsx("mt-1.5 text-lg font-semibold", paused ? "text-warn" : "text-long")}>{paused ? "Paused" : "Publishing"}</div>
          <p className="mt-1 text-xs text-muted">
            {paused
              ? `Paused by ${ov.publishing.by ?? "?"}${ov.publishing.at ? ` ${ago(ov.publishing.at)}` : ""}. Open signals are still tracked and their targets and stops still posted.`
              : "Pause stops new signals at once (tracked privately instead). Open signals keep every update. Also /pause and /resume in the admin chat."}
          </p>
          <button className={clsx("btn mt-4 w-full", !paused && "border-warn/40 text-warn")} disabled={toggle.isPending} onClick={() => toggle.mutate()}>
            {paused ? <><Play size={14} /> Resume new signals</> : <><Pause size={14} /> Pause all new signals</>}
          </button>
          {toggle.error && <p className="mt-2 text-xs text-short">{(toggle.error as Error).message}</p>}
        </div>
        <div>
          <div className="label">Watch {ov.risk_watch.at && <span className="normal-case tracking-normal text-faint">· checked {stamp(ov.risk_watch.at)} {tz()}</span>}</div>
          {measures.length ? (
            <div className="mt-1 divide-y divide-line/60">{measures.map((m) => <WatchRow key={m.label} m={m} />)}</div>
          ) : (
            <p className="mt-2 text-sm text-muted">Computed by the engine after each 4H check and each closed signal.</p>
          )}
        </div>
      </div>
    </Card>
  );
}

function Telegram({ ov }: { ov: AdminOverview }) {
  const [chat, setChat] = useState("");
  const test = useMutation({ mutationFn: () => api.admin.telegramTest(chat || undefined) });
  const rules = useMutation({ mutationFn: api.admin.telegramRules });
  const t = ov.telegram;
  return (
    <Card>
      <CardHeader title="Telegram" hint="Bot token from @BotFather · the bot must be an admin of the channel" />
      <div className="space-y-4 p-4 sm:p-5">
        {!t.enabled ? (
          <p className="text-sm text-muted">Disabled. Set <code className="num text-ink">TELEGRAM_BOT_TOKEN</code> and <code className="num text-ink">TELEGRAM_CHANNEL_ID</code>, then restart the engine.</p>
        ) : (
          <dl className="grid grid-cols-2 gap-y-2 text-sm">
            <dt className="text-muted">Bot</dt><dd className="num text-right">{t.bot?.bot ? `@${t.bot.bot}` : t.bot?.error ? <span className="text-short">{t.bot.error}</span> : "connecting…"}</dd>
            <dt className="text-muted">Channel</dt><dd className="num text-right">{t.channel_id ?? "—"}</dd>
            <dt className="text-muted">DM subscribers</dt><dd className="num text-right">{t.dm_enabled ? t.subscribers : "disabled"}</dd>
            <dt className="text-muted">Ops alerts</dt>
            <dd className="num text-right">{t.admin_chats ? `${t.admin_chats} admin chat${t.admin_chats > 1 ? "s" : ""}` : <span className="text-warn" title="Set TELEGRAM_ADMIN_CHAT_IDS (send /id to the bot)">off</span>}</dd>
            <dt className="text-muted">Queue</dt><dd className="num text-right">{t.queue.pending ?? 0} pending · {t.queue.sent ?? 0} sent · <span className={(t.queue.failed ?? 0) ? "text-short" : ""}>{t.queue.failed ?? 0} failed</span></dd>
          </dl>
        )}
        <div className="flex gap-2">
          <input className="input" placeholder={t.channel_id ?? "chat id or @channel"} value={chat} onChange={(e) => setChat(e.target.value)} disabled={!t.enabled} />
          <button className="btn shrink-0" disabled={!t.enabled || test.isPending} onClick={() => test.mutate()}><Send size={14} /> Test</button>
        </div>
        {test.isSuccess && <p className="text-xs text-long">Queued for {test.data.chat_id}. Delivered by the engine within a few seconds.</p>}
        {test.error && <p className="text-xs text-short">{(test.error as Error).message}</p>}
        <div className="flex items-center justify-between gap-3 border-t border-line pt-4">
          <p className="text-xs text-muted">Member rules: posted in the channel and pinned (in a channel the bot's “Edit messages of others” right allows pinning).</p>
          <button className="btn shrink-0" disabled={!t.enabled || !t.channel_id || rules.isPending} onClick={() => rules.mutate()}><Pin size={14} /> Post &amp; pin rules</button>
        </div>
        {rules.isSuccess && <p className="text-xs text-long">Rules queued for {rules.data.chat_id}.</p>}
        {rules.error && <p className="text-xs text-short">{(rules.error as Error).message}</p>}
      </div>
    </Card>
  );
}

function Events({ ov }: { ov: AdminOverview }) {
  return (
    <Card>
      <CardHeader title="Engine events" hint="Most recent first" />
      {!ov.events.length ? <Empty title="No events yet" /> : (
        <div className="max-h-[440px] overflow-y-auto">
          <table className="w-full text-sm">
            <tbody>
              {ov.events.map((e) => (
                <tr key={e.id} className="table-row align-top">
                  <td className="num whitespace-nowrap px-4 py-2 text-xs text-faint sm:px-5" title={e.ts}>{ago(e.ts)}</td>
                  <td className="px-2 py-2"><Badge tone={e.level === "error" ? "short" : e.level === "warning" ? "warn" : "neutral"}>{e.kind}</Badge></td>
                  <td className="px-3 py-2 text-muted sm:pr-5">{e.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

const INVITE_TONE = { open: "long", used: "neutral", revoked: "short", expired: "warn" } as const;

/** Invite-only membership: one link per person, dead once the account exists. */
function Members() {
  const qc = useQueryClient();
  const invites = useQuery({ queryKey: ["admin", "invitations"], queryFn: api.admin.invitations });
  const members = useQuery({ queryKey: ["admin", "members"], queryFn: api.admin.members });
  const [note, setNote] = useState("");
  const [made, setMade] = useState<(Invitation & { url: string }) | null>(null);
  const [copied, setCopied] = useState(false);
  const refresh = () => qc.invalidateQueries({ queryKey: ["admin"] });
  const create = useMutation({
    mutationFn: () => api.admin.invite(note),
    onSuccess: (inv) => {
      setMade(inv);
      setCopied(false);
      setNote("");
      refresh();
    },
  });
  const revoke = useMutation({ mutationFn: (id: number) => api.admin.revokeInvite(id), onSuccess: refresh });
  const toggle = useMutation({ mutationFn: (m: { id: number; active: boolean }) => api.admin.setMember(m.id, m.active), onSuccess: refresh });
  const copy = async () => {
    if (!made) return;
    try {
      await navigator.clipboard.writeText(made.url);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };
  return (
    <Card>
      <CardHeader title="Members & invitations" hint="New members join only with a personal invitation link. Each link creates one account, then stops working. Unused links expire after 7 days." />
      <div className="grid gap-6 p-4 sm:p-5 lg:grid-cols-2">
        <div>
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); create.mutate(); }}>
            <input className="input" placeholder="Who is it for? (e.g. Rahul, Telegram @rahul)" value={note} maxLength={120} onChange={(e) => setNote(e.target.value)} />
            <button className="btn btn-primary shrink-0" disabled={create.isPending}><UserPlus size={14} /> Invite</button>
          </form>
          {create.error && <p className="mt-2 text-xs text-short">{(create.error as ApiError).message}</p>}
          {made && (
            <div className="mt-3 rounded-md border border-accent/40 bg-accent/10 p-3 text-xs">
              <div className="font-medium text-ink">Invitation for {made.note || "a new member"} — copy it now, it is shown only once</div>
              <div className="mt-2 flex items-center gap-2">
                <code className="num min-w-0 flex-1 truncate rounded bg-raised px-2 py-1.5">{made.url}</code>
                <button type="button" className="btn shrink-0 px-2" onClick={copy}><Copy size={13} /> {copied ? "Copied" : "Copy"}</button>
              </div>
            </div>
          )}
          <div className="mt-4 max-h-72 overflow-y-auto">
            <table className="w-full text-sm">
              <thead><tr className="table-head"><th className="py-2 pr-2">For</th><th className="pr-2">Created</th><th className="pr-2">Status</th><th /></tr></thead>
              <tbody>
                {(invites.data ?? []).map((i) => (
                  <tr key={i.id} className="table-row">
                    <td className="py-2 pr-2">{i.note || <span className="text-faint">—</span>}</td>
                    <td className="num pr-2 text-xs text-muted">{stamp(i.created_at)}</td>
                    <td className="pr-2"><Badge tone={INVITE_TONE[i.state]}>{i.state}</Badge></td>
                    <td className="text-right">{i.state === "open" && <button className="text-xs text-short hover:underline" onClick={() => revoke.mutate(i.id)}>Revoke</button>}</td>
                  </tr>
                ))}
                {!invites.data?.length && <tr><td colSpan={4} className="py-4 text-xs text-faint">No invitations yet.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
        <div>
          <div className="label mb-2">Members · {(members.data ?? []).filter((m) => m.active).length} active</div>
          <div className="max-h-96 overflow-y-auto">
            <table className="w-full text-sm">
              <thead><tr className="table-head"><th className="py-2 pr-2">Username</th><th className="pr-2">Joined</th><th className="pr-2">Last sign-in</th><th /></tr></thead>
              <tbody>
                {(members.data ?? []).map((m) => (
                  <tr key={m.id} className={clsx("table-row", !m.active && "opacity-60")}>
                    <td className="py-2 pr-2 font-medium">{m.username}</td>
                    <td className="num pr-2 text-xs text-muted">{stamp(m.created_at)}</td>
                    <td className="num pr-2 text-xs text-muted">{m.last_login_at ? stamp(m.last_login_at) : "—"}</td>
                    <td className="text-right">
                      <button className={clsx("text-xs hover:underline", m.active ? "text-short" : "text-long")} onClick={() => toggle.mutate({ id: m.id, active: !m.active })}>
                        {m.active ? "Disable" : "Enable"}
                      </button>
                    </td>
                  </tr>
                ))}
                {!members.data?.length && <tr><td colSpan={4} className="py-4 text-xs text-faint">No members yet. Send an invitation to add the first one.</td></tr>}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-2xs text-faint">A disabled member is signed out at once and cannot sign in until enabled again.</p>
        </div>
      </div>
    </Card>
  );
}

export default function Admin() {
  const qc = useQueryClient();
  const me = useMe();
  const isAdmin = me.data?.role === "admin";
  const ov = useQuery({ queryKey: ["admin", "overview"], queryFn: api.admin.overview, enabled: isAdmin, refetchInterval: 15_000 });
  const logout = useMutation({ mutationFn: api.auth.logout, onSuccess: () => qc.resetQueries() });

  if (me.isLoading) return <Skeleton className="mx-auto h-64 max-w-sm" />;
  if (!me.data) {
    // not signed in (e.g. on a public site, where the sign-in screen is never forced): sign in here
    return (
      <Card className="mx-auto max-w-sm p-6">
        <h1 className="mb-4 font-semibold">Admin sign in</h1>
        <LoginForm onSignedIn={() => qc.invalidateQueries()} />
      </Card>
    );
  }
  if (!isAdmin) return <Card><Empty title="Admin only">The admin console is for the KorouX super admin.</Empty></Card>;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <ShieldCheck className="text-accent" size={22} />
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">Admin console</h1>
            <p className="text-sm text-muted">Signed in as {me.data?.username} · super admin</p>
          </div>
        </div>
        <div className="flex gap-2">
          <button className="btn" onClick={() => ov.refetch()}><RefreshCw size={14} className={ov.isFetching ? "animate-spin" : ""} /> Refresh</button>
          <button className="btn" onClick={() => logout.mutate()}><LogOut size={14} /> Sign out</button>
        </div>
      </div>
      <Members />
      {!ov.data ? <Skeleton className="h-96" /> : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <Health ov={ov.data} />
            <Telegram ov={ov.data} />
          </div>
          <RiskGuard ov={ov.data} />
          <Strategies ov={ov.data} />
          <Events ov={ov.data} />
        </>
      )}
    </div>
  );
}
