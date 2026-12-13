"""Every strategy forced to a 1:2 single target (stop k ATR, target 2k ATR). Results in R, 2022-26, channel hours."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/r15/research")
import meta_label as M, tp_ladder as L
from backtest import indicators as ta
from backtest.engine import simulate
frames = M.load("4h")
IST = pd.Timedelta(hours=5, minutes=30)
sig = L.load_signals()
def sides_from(rows, df):
    side = np.zeros(len(df), np.int8)
    i = df.ts.searchsorted(rows.entry_time.to_numpy()) - 1
    side[i] = rows.side.to_numpy(); return side
def ml_sides(tag, thr, sym, df):
    P = PRE[tag]; mine = P[P.symbol == sym]
    sub = mine[mine.prob >= (mine[thr] if isinstance(thr, str) else thr)].sort_values("prob").drop_duplicates("bar", keep="last")
    side = np.zeros(len(df), np.int8); side[sub.bar.to_numpy()] = sub.side.to_numpy(); return side
PRE = {t: pd.read_parquet(f"{M.RESULTS}/meta_preds_{t}.parquet") for t in ("4h_tp0.5_sl3.0_b24", "4h_tp2.0_sl1.0_b24", "4h_tp3.0_sl2.0_b48")}
C_THR = 0.88087
def run(name, side_fn, sl, bars):
    out = []
    for s, (df, _) in frames.items():
        side = side_fn(s, df)
        if not side.any(): continue
        a = ta.atr(df.high, df.low, df.close, 14).to_numpy()
        t = simulate(df, {"side": side, "tp_d": 2 * sl * a, "sl_d": sl * a}, max_bars=bars, symbol=s,
                     cost_entry=M.COST["entry"], cost_tp=M.COST["tp"], cost_exit=M.COST["exit"])
        t["risk"] = (sl * a)[df.ts.searchsorted(t.entry_time.to_numpy()) - 1] / t.entry
        out.append(t)
    t = pd.concat(out); t["entry_time"] = pd.to_datetime(t.entry_time, utc=True)
    t = t[t.entry_time >= "2022-01-01"]
    ist = t.entry_time + IST; m = ist.dt.hour * 60 + ist.dt.minute
    t = t[(m >= 540) & (m < 1380)].sort_values("exit_time")
    r = t.pnl / t.risk; cum = r.cumsum().to_numpy(); dd = (np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()
    yrs = " ".join(f"{y % 100}:{q.sum():+.0f}R" for y, q in r.groupby(t.entry_time.dt.year))
    print(f"{name:<44} n={len(t):>5} win {(r > 0).mean() * 100:4.1f}% · total {r.sum():+6.0f}R · avg {r.mean():+.3f}R · worst run-down {dd:.0f}R · {yrs}", flush=True)
for sl in (1.0, 1.5, 2.0):
    print(f"--- stop {sl} ATR, target {2 * sl} ATR (1:2) ---")
    for code, lab, bars in (("RGP-4H", "A Regime Pullback", 48), ("RSR-4H", "B Sweep Reversal", 24)):
        run(lab, lambda s, df, c=code: sides_from(sig[(sig.strategy == c) & (sig.symbol == s)], df), sl, 48)
    run("C ML-Ranked (its signals, 1:2 exits)", lambda s, df: ml_sides("4h_tp0.5_sl3.0_b24", C_THR, s, df), sl, 48)
    run("D ML Swing (its signals, 1:2 exits)", lambda s, df: ml_sides("4h_tp3.0_sl2.0_b48", "thr_cal950", s, df), sl, 48)
print("--- model trained for 1:2 (stop 1 ATR, target 2 ATR, 24 candles), top 5% ---")
run("ML 1:2 model", lambda s, df: ml_sides("4h_tp2.0_sl1.0_b24", "thr_cal950", s, df), 1.0, 24)
