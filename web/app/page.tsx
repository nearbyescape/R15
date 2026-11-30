"use client";
import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { ActivityPanel } from "@/components/ActivityPanel";
import { Hero } from "@/components/Hero";
import { Learn } from "@/components/Learn";
import { Logo } from "@/components/Logo";
import { LiveChart } from "@/components/LiveChart";
import { Markets } from "@/components/Markets";
import { Navbar } from "@/components/Navbar";
import { Performance } from "@/components/Performance";
import { Positions } from "@/components/Positions";
import { SettingsDialog } from "@/components/SettingsDialog";
import { SignalFeed } from "@/components/SignalFeed";
import { Ticker } from "@/components/Ticker";
import { alertsEnabled, disableAlerts, enableAlerts } from "@/lib/alerts";
import { PRODUCT } from "@/lib/config";
import { get } from "@/lib/api";
import type { Me } from "@/lib/types";
import { useDashboard } from "@/lib/useDashboard";

export default function Page() {
  const [me, setMe] = useState<Me | null>(null);
  useEffect(() => { get<Me>("/api/auth/me").then(setMe).catch(() => undefined); }, []);
  if (!me) return (
    <div className="grid min-h-screen place-items-center">
      <motion.div animate={{ opacity: [0.4, 1, 0.4] }} transition={{ duration: 1.6, repeat: Infinity }}><Logo height={40} /></motion.div>
    </div>
  );
  return <Dashboard me={me} />;
}

function Dashboard({ me }: { me: Me }) {
  const d = useDashboard();
  const [alerts, setAlerts] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  useEffect(() => setAlerts(alertsEnabled()), []);
  const toggleAlerts = async () => {
    if (alerts) { disableAlerts(); setAlerts(false); } else { await enableAlerts(); setAlerts(true); }
  };
  return (
    <main className="pb-16">
      <Navbar feed={d.feed} latency={d.stats.latency} engineUp={d.engineUp} alerts={alerts} onAlerts={toggleAlerts} onSettings={() => setSettingsOpen(true)} me={me} />
      <Ticker markets={d.overview?.markets ?? []} ticks={d.ticks} />
      <div className="mx-auto mt-6 max-w-[1400px] space-y-6 px-4 sm:px-6">
        <Hero overview={d.overview} perf={d.performance} positions={d.positions} orders={d.orders} />
        <Markets markets={d.overview?.markets ?? []} ticks={d.ticks} />
        <div className="grid gap-6 xl:grid-cols-[1fr_420px]">
          <LiveChart charts={d.charts} ticks={d.ticks} trades={d.trades} />
          <ActivityPanel activity={d.activity} tps={d.stats.tps} latency={d.stats.latency} />
        </div>
        <div className="grid gap-6 xl:grid-cols-[1fr_420px]">
          <Positions positions={d.positions} orders={d.orders} charts={d.charts} ticks={d.ticks} />
          <SignalFeed signals={d.signals} positions={d.positions} orders={d.orders} ticks={d.ticks} charts={d.charts} />
        </div>
        <Learn />
        <Performance perf={d.performance} />
        <motion.footer initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="px-2 pt-4 text-xs leading-relaxed text-muted">
          {PRODUCT} is a private platform showing signals from a systematic trend-following model for research and paper trading. Futures trading carries a
          high risk of loss; past and simulated results do not guarantee future returns. You place and manage every order yourself.
        </motion.footer>
      </div>
      <SettingsDialog open={settingsOpen} onClose={() => setSettingsOpen(false)} settings={d.overview?.settings} onSaved={d.reload} isAdmin={me.role === "super_admin"} />
    </main>
  );
}
