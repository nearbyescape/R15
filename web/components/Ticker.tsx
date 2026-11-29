"use client";
import { NAME } from "@/lib/config";
import { pct, price } from "@/lib/format";
import type { Market, Tick } from "@/lib/types";

export function Ticker({ markets, ticks }: { markets: Market[]; ticks: Record<string, Tick> }) {
  const items = markets.length ? markets : [];
  const row = items.map((m) => {
    const p = ticks[m.asset]?.price ?? m.price;
    const ch = m.change_24h_pct + (ticks[m.asset] ? (100 * (p - m.price)) / m.price : 0);
    return (
      <span key={m.asset} className="mx-5 inline-flex items-center gap-2 text-[14px] font-semibold">
        <span>{NAME[m.asset].toUpperCase()}</span>
        <span className="num text-body">${price(p, m.asset)}</span>
        <span className={`num ${ch >= 0 ? "text-gain" : "text-loss"}`}>{ch >= 0 ? "▲" : "▼"} {pct(ch).replace("+", "")}</span>
        <span className="text-muted">·</span>
      </span>
    );
  });
  return (
    <div className="relative mt-3 overflow-hidden border-y border-line bg-card/60 py-2" aria-label="Live prices">
      <div className="flex w-max animate-marquee whitespace-nowrap hover:[animation-play-state:paused]">
        {row}{row}{row}{row}
      </div>
    </div>
  );
}
