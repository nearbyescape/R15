"use client";
import { motion } from "framer-motion";

export const CHART_KEY: { swatch: string; name: string; what: string }[] = [
  { swatch: "bg-info h-[3px]", name: "Blue line · EMA 200", what: "The trend filter. Price above it: the system only buys (long). Below it: it only sells short." },
  { swatch: "border-t-2 border-dashed border-lime-deep", name: "Green dashed · 20-bar channel", what: "Highest high / lowest low of the last 20 candles (≈3 days). A 4h close beyond it is the fastest entry trigger." },
  { swatch: "border-t-2 border-dotted border-muted", name: "Grey dotted · 100-bar channel", what: "The slowest trigger (≈17 days). Between 20 and 100 the system also uses 35, 55 and 75-bar levels." },
  { swatch: "border-t-2 border-dashed border-loss", name: "Red dashed · your stop", what: "Exit level for an open trade. It ratchets toward the channel midline at every 4h close and never moves back." },
  { swatch: "bg-lime-deep h-[3px]", name: "Green solid · limit order", what: "Entry price for the next candle. Place it as a limit order; cancel it if not filled before the next close." },
  { swatch: "", name: "▲ ▼ L/S + number", what: "An entry: L = long, S = short, the number is the breakout length (×n when several sleeves entered together)." },
  { swatch: "", name: "● +1.2R / −0.8R", what: "An exit, with the result in R. 1R = the amount risked on that trade (1% of capital at Standard risk)." },
];

export const STAGE_KEY: Record<string, string> = {
  "cycle.start": "A new 4-hour candle just closed; the machine starts a full check.",
  "data.fetch": "Downloads the latest closed candles from Binance futures (time in ms).",
  "data.fallback": "Live API unreachable, so it used the public archive instead.",
  "data.iv": "Refreshes implied volatility from the options market (Deribit DVOL, CBOE GVZ).",
  "iv.size": "Turns implied volatility into a size multiplier: calmer market = bigger size, wild = smaller.",
  signals: "Computes the EMA 200 and the 5 breakout channels and checks whether price closed beyond one.",
  portfolio: "Replays the paper account through the rules to know exactly which trades are open.",
  risk: "Checks the safety caps: total open risk and leverage across all positions.",
  orders: "Prepares the limit orders to place for the next candle, sized to your capital.",
  diff: "Compares with the previous check to find new orders, fills, stop moves and exits.",
  notify: "Sends the alerts to your phone and browser.",
  "cycle.done": "Check finished; total time in ms.",
  watch: "Waiting for the next candle; shows the countdown.",
  "watch.live": "Live price check (every few seconds): distance to the next breakout and to your stops.",
};

const STEPS = [
  ["Read the trend", "Every 4 hours, KorouX checks whether price is above or below its 200-candle average. That decides the direction: long only, or short only."],
  ["Wait for a breakout", "It enters when a candle closes beyond the highest high (or lowest low) of the last 20, 35, 55, 75 or 100 candles: five separate 'sleeves'."],
  ["Size the risk", "Each sleeve risks a fixed share of your capital between entry and stop, adjusted for volatility and capped across the portfolio."],
  ["Place a limit order", "You place the order at the shown price. It is valid only until the next 4h close."],
  ["Ratchet the stop", "After each close, the stop moves toward the middle of the breakout channel and never backwards, locking in profit as the trend runs."],
  ["Let the stop exit", "There's no fixed target. Most trades are small losses; a few long trends pay for them. That's why you keep trades open until the stop is hit."],
];
const TERMS = [
  ["R", "The amount risked on a trade. +2R means it made twice what it risked."], ["Sleeve", "One of the five breakout lengths, each trading independently at 1/5 size."],
  ["Breakout", "A 4h close above the channel high (long) or below the channel low (short)."], ["Midline stop", "Halfway between the channel high and low; the stop ratchets toward it."],
  ["Vol target", "Positions shrink when the whole portfolio has been swinging hard, and grow when it's calm."], ["Paper account", "A simulated account that follows every signal, so results are tracked honestly."],
];

export function Learn() {
  return (
    <section id="learn" className="card overflow-hidden">
      <div className="border-b border-line px-5 py-4">
        <h2 className="text-[17px] font-extrabold">How KorouX trades</h2>
        <p className="text-xs text-muted">The complete rulebook, step by step. Nothing is hidden.</p>
      </div>
      <div className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
        {STEPS.map(([t, d], i) => (
          <motion.div key={t} initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-40px" }} transition={{ delay: i * 0.06 }}
            className="rounded-2xl bg-soft p-4">
            <div className="flex items-center gap-2"><span className="grid h-7 w-7 place-items-center rounded-full bg-[#121319] text-xs font-extrabold text-lime">{i + 1}</span><span className="font-extrabold">{t}</span></div>
            <p className="mt-2 text-[13px] leading-relaxed text-body">{d}</p>
          </motion.div>
        ))}
      </div>
      <div className="border-t border-line px-5 py-4">
        <h3 className="text-sm font-extrabold">Glossary</h3>
        <dl className="mt-2 grid gap-x-6 gap-y-2 text-[13px] sm:grid-cols-2">
          {TERMS.map(([t, d]) => <div key={t}><dt className="inline font-extrabold">{t}: </dt><dd className="inline text-body">{d}</dd></div>)}
        </dl>
      </div>
    </section>
  );
}

export function ChartKey() {
  return (
    <details className="group border-t border-line px-5 py-3" open>
      <summary className="cursor-pointer list-none text-sm font-extrabold"><span className="mr-1 inline-block transition group-open:rotate-90">›</span> How to read this chart</summary>
      <ul className="mt-3 grid gap-x-6 gap-y-2.5 sm:grid-cols-2">
        {CHART_KEY.map((k) => (
          <li key={k.name} className="flex gap-3 text-[13px]">
            <span className="mt-2 w-6 shrink-0">{k.swatch ? <span className={`block w-6 ${k.swatch}`} /> : null}</span>
            <span><b>{k.name}</b><span className="block text-body">{k.what}</span></span>
          </li>
        ))}
      </ul>
    </details>
  );
}
