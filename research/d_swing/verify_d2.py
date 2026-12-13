"""D v2 on 1h paths with the live lifecycle (trailing stop at 4H closes), plus the full A+B+C+D channel."""
import sys
from datetime import timedelta
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/r15/research"); sys.path.insert(0, "/home/user/r15/backend")
import meta_label as M, tp_ladder as L
from backtest import indicators as ta
from app.core.lifecycle import Bar, Costs, TradeState, Trail, pnl, step
SP = "/tmp/claude-0/-home-user-XP/da8c7feb-98b4-5cfe-99ae-aee09837fc23/scratchpad/r15"
IST = pd.Timedelta(hours=5, minutes=30)
def pubmask(t):
    m = (t + IST).dt.hour * 60 + (t + IST).dt.minute; return (m >= 540) & (m < 1380)
abc = pd.read_parquet(f"{SP}/combo.parquet"); abc = abc[abc.strategy != "MLS-4H"]
sg = L.load_signals(); pr = sg.strategy.map({"RGP-4H": 0, "RSR-4H": 1, "MLR-4H": 2})
sg = sg[~sg.assign(p=pr).sort_values("p").duplicated(["entry_time", "symbol"]).sort_index()]
sg = sg[(sg.entry_time >= "2022-01-01") & pubmask(sg.entry_time)]
taken = set(zip(sg.entry_time, sg.symbol))
frames = M.load("4h")
D = pd.read_parquet(f"{M.RESULTS}/meta_preds_4h_tp3.0_sl2.0_b48.parquet")
C = pd.read_parquet(f"{M.RESULTS}/meta_preds_4h_tp0.5_sl3.0_b24.parquet").set_index(["symbol", "bar", "side"]).prob
rows = []
for s, (df, _) in frames.items():
    a = ta.atr(df.high, df.low, df.close, 14).to_numpy()
    for r in D[(D.symbol == s) & (D.prob >= D.thr_cal950)].itertuples():
        i = int(r.bar)
        if i + 1 >= len(df): continue
        rows.append(dict(symbol=s, bar=i, side=int(r.side), prob=r.prob, atr=a[i], entry=df.ts.iloc[i + 1],
                         cprob=C.get((s, i, int(r.side)), np.nan)))
K = pd.DataFrame(rows).sort_values("prob", ascending=False).drop_duplicates(["symbol", "bar"])
K = K[(K.entry >= "2022-01-01") & pubmask(K.entry)]
K = K[[(e, y) not in taken for e, y in zip(K.entry, K.symbol)]]
cmed_sel = K[K.entry < "2024-01-01"].cprob.median(); cmed_all = K.cprob.median()
print(f"C-agree level: median C score of D candidates 2022-23 = {cmed_sel:.4f} (2022-26: {cmed_all:.4f})")
paths = L.load_paths("1h", sorted(K.symbol.unique()))
costs = Costs()

def run(sel, target_r=6.0, cap_side=3, per_candle=5):
    busy, opens, out = {}, [], []
    for t, grp in sel.sort_values(["entry", "prob"], ascending=[True, False]).groupby("entry", sort=True):
        opens[:] = [o for o in opens if o[0] > t]; n = 0
        for g in grp.itertuples():
            if n >= per_candle or busy.get(g.symbol, t) > t: continue
            if sum(o[1] == g.side for o in opens) >= cap_side: continue
            ts, o, h, lo, c = paths[g.symbol]
            i = int(np.searchsorted(ts, np.datetime64(t.tz_convert(None).to_datetime64(), "ns")))
            if i >= len(ts): continue
            e = float(o[i]); risk = 2.0 * g.atr; t0 = t.to_pydatetime()
            st = TradeState(g.side, e, e + g.side * target_r * risk, e - g.side * risk, t0, t0 + timedelta(hours=4 * 48),
                            trail=Trail(dist=2.0 * g.atr, trigger=e + g.side * risk, lock=e + g.side * 0.1 * risk))
            for j in range(i, min(len(ts), i + 48 * 4)):
                if step(st, Bar(t0 + timedelta(hours=j - i), t0 + timedelta(hours=j - i + 1), o[j], h[j], lo[j], c[j])): break
            if not st.closed: continue
            x = pnl(st, costs); ex = pd.Timestamp(st.exit_at)
            busy[g.symbol] = ex; opens.append((ex, g.side)); n += 1
            out.append({"entry": t, "exit": ex, "net": x["net"], "r": x["r"], "side": g.side, "strategy": "MLS-4H",
                        "reason": st.exit_reason, "risk_end": ex})
    return pd.DataFrame(out)

def report(name, x, risk=0.005):
    x = x.sort_values("exit"); r = x.r.to_numpy(); cum = r.cumsum()
    ddR = (np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()
    eq = np.cumprod(1 + r * risk); dd = (1 - eq / np.maximum.accumulate(eq)).max() * 100
    w, l = x.r[x.r > 0], x.r[x.r <= 0]
    yrs = " ".join(f"{y % 100}:{q.r.sum():+.0f}R" for y, q in x.groupby(x.entry.dt.year))
    print(f"{name:<38} n={len(x):>5} {len(x) / 1800:.2f}/day win {(x.r > 0).mean() * 100:4.1f}% avg win {w.mean():+.2f}R loss {l.mean():+.2f}R "
          f"total {r.sum():+.0f}R drop {ddR:.0f}R · @0.5%: {(eq[-1] - 1) * 100:+.0f}% maxdrop {dd:.1f}% · {yrs}", flush=True)
    return x

agree = K[K.cprob >= cmed_sel]
print("--- D alone (1h paths, live lifecycle) ---")
d_base = report("D v1-style signals, trail, no cap", run(K, cap_side=99))
d2 = report("D v2: trail + C agrees + max 3/dir", run(agree))
report("D v2 with target 3R instead of 6R", run(agree, target_r=3.0))
report("D v2, no far target (100R)", run(agree, target_r=100.0))
print("reasons:", (d2.reason.value_counts(normalize=True) * 100).round(0).to_dict())
print("--- channel ---")
abc_r = abc[["entry", "exit", "net", "r", "side", "strategy", "risk_end"]]
report("A+B+C", abc_r)
book = report("A+B+C + D v2", pd.concat([abc_r, d2]))
report("A+B+C + D v2 (D at 0.25%)", pd.concat([abc_r, d2.assign(r=d2.r / 2)]))
for lo, hi in (("2022", "2024"), ("2024", "2027")):
    q = book[(book.entry >= lo) & (book.entry < hi)]
    report(f"  A+B+C+D v2 {lo}-{int(hi) - 1}", q)
book.to_parquet(f"{SP}/book_d2.parquet")
