import { Component, useEffect, useState, type ErrorInfo, type ReactNode } from "react";
import { Wordmark } from "./bits";

/** Remove service workers and caches left by the app that used this domain before, then reload. */
export async function resetSite(): Promise<void> {
  try {
    const regs = (await navigator.serviceWorker?.getRegistrations()) ?? [];
    await Promise.all(regs.map((r) => r.unregister()));
  } catch { /* not supported */ }
  try {
    const keys = (await caches?.keys()) ?? [];
    await Promise.all(keys.map((k) => caches.delete(k)));
  } catch { /* not supported */ }
  window.location.reload();
}

/** KorouX uses no service worker: if one is installed (left by the earlier app), remove it and reload once. */
export async function removeStaleServiceWorkers(): Promise<void> {
  try {
    const regs = (await navigator.serviceWorker?.getRegistrations()) ?? [];
    if (!regs.length) return;
    if (sessionStorage.getItem("kx-sw-reset")) return; // reloaded once already
    sessionStorage.setItem("kx-sw-reset", "1");
    await resetSite();
  } catch { /* private mode or unsupported */ }
}

function Screen({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <main className="grid min-h-screen place-items-center bg-bg px-4">
      <div className="flex max-w-sm flex-col items-center gap-5 text-center">
        <Wordmark className="h-12" />
        <div className="text-sm font-medium text-ink">{title}</div>
        {children}
      </div>
    </main>
  );
}

function Buttons() {
  return (
    <div className="flex gap-2">
      <button className="btn" onClick={() => window.location.reload()}>Reload</button>
      <button className="btn" onClick={() => void resetSite()}>Reset site</button>
    </div>
  );
}

/** Shown while the first request is pending; offers a way out if it never answers. */
export function Loading() {
  const [slow, setSlow] = useState(false);
  useEffect(() => { const t = setTimeout(() => setSlow(true), 10_000); return () => clearTimeout(t); }, []);
  return (
    <Screen title={slow ? "KorouX is taking too long to answer" : "Loading…"}>
      {!slow && <div className="h-5 w-5 animate-spin rounded-full border-2 border-line border-t-accent" />}
      {slow && (
        <>
          <p className="text-xs text-muted">Check your connection and reload. If this keeps happening, Reset site clears what an older
            version of this site left in your browser (you stay signed in).</p>
          <Buttons />
        </>
      )}
    </Screen>
  );
}

/** The server answered with an error other than "please sign in". */
export function Unavailable({ status }: { status?: number }) {
  return (
    <Screen title="KorouX is not reachable right now">
      <p className="text-xs text-muted">{status ? `The server answered ${status}. ` : ""}Try again in a minute.</p>
      <Buttons />
    </Screen>
  );
}

/** Any error while drawing a page shows this instead of a blank screen. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error("KorouX page error", error, info.componentStack); }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <Screen title="Something went wrong on this page">
        <p className="break-all font-mono text-2xs text-muted">{String(this.state.error.message).slice(0, 300)}</p>
        <Buttons />
      </Screen>
    );
  }
}
