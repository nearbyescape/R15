"""Trend strategies with >= 1:2 risk-reward (KorouX, Dec 2026), 10 coins, 4H. Choose on 2018-21, check on 2022-26.

Pass, fixed before the run: 2022-26 profit factor >= 1.2, >= 3 of 5 years positive, max fall <= 25% at 0.5% risk.
Result: none of 72 settings passed (2022-26 PF median 1.03, best 1.19); see results/trend_rr2.txt.
"""
import sys
from pathlib import Path

import numpy as np, pandas as pd
from numba import njit
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))
from app.core import indicators as ta

P = HERE / "data" / "parquet"  # python research/data/fetch_klines.py --source binance --market spot --intervals 4h
COINS = "BTC ETH BNB SOL XRP ADA DOGE AVAX LINK DOT".split()
CE, CT, CX = 0.0007, 0.0002, 0.0008


@njit(cache=True)
def sim(o, h, l, c, atr, sig, stop_k, tp1, tp2, size1, max_bars):
    """One position at a time. Entry next open. Stop first if a candle touches stop and target.
    Returns per-trade arrays: entry index, side, R result, net result."""
    n = len(o)
    ei = np.full(n, -1); side_o = np.zeros(n, np.int8); rr = np.zeros(n); net = np.zeros(n)
    k = 0; i = 0
    while i < n - 1:
        s = sig[i]
        a = atr[i]
        if s == 0 or not np.isfinite(a) or a <= 0:
            i += 1; continue
        e = i + 1; ep = o[e]; risk = stop_k * a
        stop = ep - s * risk; t1 = ep + s * tp1 * risk; t2 = ep + s * tp2 * risk
        filled1 = False; done = False; res = 0.0; cost = CE; j = e
        last = min(n - 1, e + max_bars - 1)
        while j <= last:
            hi, lo, op = h[j], l[j], o[j]
            st_hit = (lo <= stop) if s == 1 else (hi >= stop)
            if st_hit:
                px = stop
                if j > e and ((op <= stop) if s == 1 else (op >= stop)):
                    px = op
                part = (1.0 - size1) if filled1 else 1.0
                res += part * s * (px - ep) / ep; cost += part * CX
                done = True; break
            t1_hit = (hi >= t1) if s == 1 else (lo <= t1)
            if not filled1 and t1_hit:
                filled1 = True
                res += size1 * s * (t1 - ep) / ep; cost += size1 * CT
                stop = ep  # break-even for the rest
                if size1 >= 1.0:
                    done = True; break
            t2_hit = (hi >= t2) if s == 1 else (lo <= t2)
            if filled1 and t2_hit:
                res += (1 - size1) * s * (t2 - ep) / ep; cost += (1 - size1) * CT
                done = True; break
            j += 1
        if not done:
            j = last
            part = (1.0 - size1) if filled1 else 1.0
            res += part * s * (c[j] - ep) / ep; cost += part * CX
        ei[k] = e; side_o[k] = s; net[k] = res - cost; rr[k] = (res - cost) / (risk / ep); k += 1
        i = j + 1
    return ei[:k], side_o[:k], rr[:k], net[:k]


btc = pd.read_parquet(f"{P}/BTCUSDT_4h.parquet")
btr = pd.Series(ta.trend(btc.close), index=btc.ts)
DATA = {}
for cn in COINS:
    df = pd.read_parquet(f"{P}/{cn}USDT_4h.parquet").reset_index(drop=True)
    c, h, l, o = df.close, df.high, df.low, df.open
    f = {"o": o.to_numpy(), "h": h.to_numpy(), "l": l.to_numpy(), "c": c.to_numpy(), "ts": df.ts,
         "atr": ta.atr(h, l, c, 14).to_numpy(), "trend": ta.trend(c),
         "btc": btr.reindex(df.ts).ffill().fillna(0).to_numpy().astype(int)}
    for n in (20, 55):
        f[f"hi{n}"] = h.rolling(n).max().shift(1).to_numpy(); f[f"lo{n}"] = l.rolling(n).min().shift(1).to_numpy()
    for m in (20, 50):
        f[f"ema{m}"] = ta.ema(c, m).to_numpy()
    mid = c.rolling(20).mean(); sd = c.rolling(20).std()
    f["bbu"], f["bbl"] = (mid + 2 * sd).to_numpy(), (mid - 2 * sd).to_numpy()
    bw = (4 * sd / mid)
    f["bwq"] = bw.rolling(120).rank(pct=True).shift(1).to_numpy()
    DATA[cn] = f


def signals(f, fam, p, btcf):
    c, h, l, o, tr = f["c"], f["h"], f["l"], f["o"], f["trend"]
    if fam == "breakout":
        lg = (c > f[f"hi{p}"]) & (tr == 1); sh = (c < f[f"lo{p}"]) & (tr == -1)
    elif fam == "pullback":
        e = f[f"ema{p}"]
        lg = (tr == 1) & (l <= e) & (c > e) & (c > o); sh = (tr == -1) & (h >= e) & (c < e) & (c < o)
    else:  # squeeze
        q = f["bwq"].copy(); q[np.isnan(q)] = 1
        lg = (q < p) & (c > f["bbu"]) & (tr >= 0); sh = (q < p) & (c < f["bbl"]) & (tr <= 0)
    if btcf:
        lg &= f["btc"] == 1; sh &= f["btc"] == -1
    return np.where(lg, 1, np.where(sh, -1, 0)).astype(np.int8)


FAMS = [("breakout", 20), ("breakout", 55), ("pullback", 20), ("pullback", 50), ("squeeze", 0.2), ("squeeze", 0.1)]
EXITS = [(sk, mode) for sk in (1.0, 1.5, 2.0) for mode in ("2R", "2R+3R")]
rows = []
for fam, p in FAMS:
    for btcf in (False, True):
        sig = {cn: signals(f, fam, p, btcf) for cn, f in DATA.items()}
        for sk, mode in EXITS:
            tp1, tp2, s1 = (2.0, 2.0, 1.0) if mode == "2R" else (2.0, 3.0, 0.5)
            tr = []
            for cn, f in DATA.items():
                ei, sd, r, nt = sim(f["o"], f["h"], f["l"], f["c"], f["atr"], sig[cn], sk, tp1, tp2, s1, 60)
                tr.append(pd.DataFrame({"t": f["ts"].iloc[ei].values, "coin": cn, "side": sd, "r": r, "net": nt}))
            t = pd.concat(tr)
            t["t"] = pd.to_datetime(t.t, utc=True)
            rows.append({"family": fam, "p": p, "btc": btcf, "stop": sk, "exit": mode, "trades": t})


def kp(t):
    if len(t) < 20: return None
    w, l_ = t.net[t.net > 0], t.net[t.net <= 0]
    eq = np.cumprod(1 + t.sort_values("t").r.clip(-1.5, 4).to_numpy() * 0.005)
    yrs = {y: float(np.prod(1 + q.r.clip(-1.5, 4).to_numpy() * 0.005) - 1) for y, q in t.groupby(t.t.dt.year)}
    return {"n": len(t), "win": (t.net > 0).mean(), "pf": w.sum() / -l_.sum() if len(l_) else np.inf, "avgR": t.r.mean(),
            "growth": eq[-1] - 1, "dd": (1 - eq / np.maximum.accumulate(eq)).max(), "years": yrs}


res = []
for r in rows:
    t = r["trades"]
    is_, oos = kp(t[(t.t >= "2018-01-01") & (t.t < "2022-01-01")]), kp(t[t.t >= "2022-01-01"])
    res.append({**{k: r[k] for k in ("family", "p", "btc", "stop", "exit")}, "is": is_, "oos": oos})

print(f"{'config':<44} | 2018-21: n win PF avgR growth dd | 2022-26: n win PF avgR growth dd | OOS years")
fmt = lambda k: "—" if not k else f"{k['n']:>4} {k['win'] * 100:4.1f}% {k['pf']:.2f} {k['avgR']:+.2f}R {k['growth'] * 100:+6.0f}% {k['dd'] * 100:4.0f}%"
for x in sorted(res, key=lambda x: -(x["is"]["pf"] if x["is"] else 0)):
    yrs = " ".join(f"{y % 100}:{v * 100:+.0f}" for y, v in x["oos"]["years"].items()) if x["oos"] else ""
    name = f"{x['family']} {x['p']} {'+BTC' if x['btc'] else '    '} stop {x['stop']} {x['exit']}"
    print(f"{name:<44} | {fmt(x['is'])} | {fmt(x['oos'])} | {yrs}")

print("\nFINALISTS (best 2018-21 PF per family, n >= 150), then the 2022-26 check:")
for fam in ("breakout", "pullback", "squeeze"):
    cand = [x for x in res if x["family"] == fam and x["is"] and x["is"]["n"] >= 150]
    if not cand: continue
    b = max(cand, key=lambda x: x["is"]["pf"])
    o = b["oos"]
    pos = sum(v > 0 for v in o["years"].values())
    ok = o["pf"] >= 1.2 and pos >= 3 and o["dd"] <= 0.25
    print(f"  {fam:<9} {b['p']} {'+BTC' if b['btc'] else ''} stop {b['stop']} ATR {b['exit']}: IS PF {b['is']['pf']:.2f} -> OOS PF {o['pf']:.2f}, "
          f"win {o['win'] * 100:.1f}%, avg {o['avgR']:+.2f}R, growth {o['growth'] * 100:+.0f}%, max drop {o['dd'] * 100:.0f}%, "
          f"{pos}/5 years positive, {o['n'] / 1747:.2f}/day -> {'PASS' if ok else 'FAIL'}")
