# Strategy D research (ML Swing)

Run from `research/` after `meta_label.py --tf 4h --tp 3.0 --sl 2.0 --bars 48` (walk-forward predictions).
Paths to the author's scratch folder at the top of each script need adjusting.

- `rr12.py`: every strategy forced to a fixed 1:2 (and 1:1.5) target, results in R.
- `improve.py`: exits and filters for D (fixed targets, trailing stop, C agreement, trend filters, open-trade caps,
  cool-downs), chosen on 2022-23 and checked on 2024-26, 4H candles.
- `verify_d2.py`: the chosen D (trailing stop + C agrees + max 3 per direction) on 1H candles with the live
  lifecycle (`backend/app/core/lifecycle.py`), alone and in the A+B+C+D channel.

Result (published hours 2022-01 → 2026-12, 0.5% risk, trail in 0.5R steps = `verify_d2.py 0.5`): D alone 554 signals,
51.1% win, +120R, max fall 11.7%; A+B+C+D +197% with a max fall of 17.9% (A+B+C: +66%, 8.5%; previous fixed 1:1.5 D: +162%, 25.4%).
