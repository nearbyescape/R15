"""Improvements on D signals (stop 2 ATR). Choose on 2022-23, check on 2024-26. R units, channel hours, one trade per coin."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/r15/research"); sys.path.insert(0, "/home/user/r15/backend")
import meta_label as M
from backtest import indicators as ta
from app.core import indicators as bta
from app.core.rules import btc_trend_for
frames = M.load("4h"); btc = frames["BTCUSDT"][0]
D = pd.read_parquet(f"{M.RESULTS}/meta_preds_4h_tp3.0_sl2.0_b48.parquet")
C = pd.read_parquet(f"{M.RESULTS}/meta_preds_4h_tp0.5_sl3.0_b24.parquet")
IST = pd.Timedelta(hours=5, minutes=30)
CE, CX, CT = 0.0007, 0.0008, 0.0002
cand = []
for s, (df, _) in frames.items():
    a = ta.atr(df.high, df.low, df.close, 14).to_numpy()
    ct, bt = bta.trend(df.close), btc_trend_for(df, None if s == "BTCUSDT" else btc)
    ema50 = ta.ema(df.close, 50).to_numpy() if hasattr(ta, "ema") else df.close.ewm(span=50).mean().to_numpy()
    mine = D[D.symbol == s]; cm = C[C.symbol == s].set_index(["bar", "side"])
    for r in mine.itertuples():
        if r.prob < r.thr_cal950: continue
        i = int(r.bar)
        if i + 1 >= len(df) or not np.isfinite(a[i]): continue
        cp = cm.prob.get((i, r.side), np.nan); cthr = cm.thr_cal900.get((i, r.side), np.nan) if "thr_cal900" in cm else np.nan
        cand.append(dict(sym=s, bar=i, side=int(r.side), prob=r.prob, p975=r.prob >= r.thr_cal975, t=df.ts.iloc[i + 1],
                         atr=a[i], ct=int(ct[i]), bt=int(bt[i]), cprob=cp, cthr=cthr))
K = pd.DataFrame(cand).sort_values("prob", ascending=False).drop_duplicates(["sym", "bar"])
K = K[K.t >= "2022-01-01"]
ist = K.t + IST; m = ist.dt.hour * 60 + ist.dt.minute; K = K[(m >= 540) & (m < 1380)]
K = K.sort_values(["t", "prob"], ascending=[True, False]).groupby("t").head(5)
C_med = K.cprob.median()

BARS=48
def sim(k, mode, R=2.0, bars=None):
    bars = bars or BARS
    df = frames[k.sym][0]; o, h, l, c = (df[x].to_numpy() for x in ("open", "high", "low", "close"))
    i0 = k.bar + 1; e = o[i0]; risk = 2.0 * k.atr; sd = k.side
    stop = e - sd * risk; tgt = None if R is None else e + sd * R * risk; best = e; be = False
    for j in range(i0, min(len(df), i0 + bars)):
        hi, lo = h[j], l[j]
        adverse = lo if sd == 1 else hi; fav = hi if sd == 1 else lo
        if (adverse - stop) * sd <= 0:  # stop first (conservative)
            px = min(o[j], stop) if sd == 1 else max(o[j], stop)
            return j, (sd * (px / e - 1) - CE - CX) / (risk / e)
        if tgt is not None and (fav - tgt) * sd >= 0:
            return j, (sd * (tgt / e - 1) - CE - CT) / (risk / e)
        cl = c[j]; best = max(best, cl) if sd == 1 else min(best, cl)
        if mode in ("be", "trail") and not be and (cl - e) * sd >= 1.0 * risk:
            stop, be = e + sd * 0.1 * risk, True
        if mode == "trail" and be:
            stop = max(stop, best - 2.0 * k.atr) if sd == 1 else min(stop, best + 2.0 * k.atr)
    j = min(len(df), i0 + bars) - 1
    return j, (sd * (c[j] / e - 1) - CE - CX) / (risk / e)


def book(sel, mode="trail", R=None, cap=99, cap_side=99, per_candle=5, cool=None, eqf=None):
    """cap: max open trades; cap_side: max open in one direction; cool=(k, n, days): after k losses in the
    last n closed trades, no new trades for `days`; eqf=n: half size while cum R < its n-trade average."""
    busy, opens, closed, out = {}, [], [], []
    pause_until = None
    sel = sel.sort_values(["t", "prob"], ascending=[True, False])
    for t, grp in sel.groupby("t", sort=True):
        taken = 0
        for k in grp.itertuples():
            opens[:] = [o for o in opens if o[0] > t]
            done = sorted([c for c in closed if c[0] <= t])
            if cool and pause_until is None or (cool and pause_until is not None and t >= pause_until):
                last = [c[1] for c in done][-cool[1]:]
                if len(last) == cool[1] and sum(x <= 0 for x in last) >= cool[0] and (pause_until is None or done[-1][0] > pause_until - pd.Timedelta(days=cool[2])):
                    pause_until = done[-1][0] + pd.Timedelta(days=cool[2])
            if pause_until is not None and t < pause_until: continue
            if taken >= per_candle or busy.get(k.sym, -1) >= k.bar: continue
            if len(opens) >= cap or sum(o[1] == k.side for o in opens) >= cap_side: continue
            j, r = sim(k, mode, R)
            df = frames[k.sym][0]; et = df.ts.iloc[min(j, len(df) - 1)] + pd.Timedelta(hours=4)
            size = 1.0
            if eqf and len(done) >= eqf:
                cr = np.cumsum([c[1] for c in done]); size = 0.5 if cr[-1] < cr[-eqf:].mean() else 1.0
            busy[k.sym] = j; opens.append((et, k.side)); closed.append((et, r * size)); taken += 1
            out.append((t, r * size))
    x = pd.DataFrame(out, columns=["t", "r"])
    res = []
    for lo, hi in (("2022", "2024"), ("2024", "2027")):
        q = x[(x.t >= lo) & (x.t < hi)].r; cum = q.cumsum().to_numpy()
        dd = (np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max() if len(cum) else 0
        res.append(f"{len(q):>4} {q.sum():+5.0f}R ({q.mean():+.2f}/t) drop {dd:3.0f}R ret/drop {q.sum() / max(dd, 1):4.1f}")
    return " | ".join(res)

Ka = K[K.cprob >= C_med]
V = [
    ("trail (base)", K, {}),
    ("max 3 new per candle", K, dict(per_candle=3)),
    ("max 2 new per candle", K, dict(per_candle=2)),
    ("max 6 open", K, dict(cap=6)),
    ("max 4 open", K, dict(cap=4)),
    ("max 3 open same direction", K, dict(cap_side=3)),
    ("max 2 open same direction", K, dict(cap_side=2)),
    ("cool-down: 4 of last 5 lost -> 2 days", K, dict(cool=(4, 5, 2))),
    ("cool-down: 6 of last 8 lost -> 3 days", K, dict(cool=(6, 8, 3))),
    ("half size below 20-trade curve average", K, dict(eqf=20)),
    ("C agrees (base)", Ka, {}),
    ("C agrees + max 3 same direction", Ka, dict(cap_side=3)),
    ("C agrees + max 2 same direction", Ka, dict(cap_side=2)),
    ("C agrees + max 4 open", Ka, dict(cap=4)),
    ("C agrees + 2 per candle", Ka, dict(per_candle=2)),
    ("C agrees + half size below curve", Ka, dict(eqf=20)),
]
print(f"{'variant':<42} {'2022-23 (choose)':<45} | 2024-26 (check)")
for name, sel, kw in V:
    print(f"{name:<42} {book(sel, **kw)}", flush=True)
