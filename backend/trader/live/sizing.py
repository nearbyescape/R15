"""Model sizing for the live engine (meta-labeling, as validated in reports/expand-* and frontier-*).

The trend system decides every trade. A gradient-boosted model scores each new signal from the market at the
signal bar (17 features: trend, volatility, momentum, volume, breakout strength, bitcoin's trend, the sleeve's
recent losses) and the position is sized x clip(p / median p, 0.5, 1.5): strong breakouts larger, weak smaller.
On average sizes stay about the same; risk moves from weak signals to strong ones.

Training is offline, on the research data (2020 onwards):   python -m trader sizing-train
It writes trader/live/models/sizing.joblib with the model, the median probability of its training set and the
scikit-learn version, so the server loads exactly what was trained (pin the same version in production).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parent / "models" / "sizing.joblib"
LEVELS = (20, 35, 55, 75, 100)
SLEEVES = [({"n_entry": n, "ema_filter": 200, "midline_stop": True, "atr_stop": 6.0}, 1 / 5) for n in LEVELS]
LO, HI = 0.5, 1.5


def label(mult: float) -> str:
    return "strong" if mult >= 1.15 else "weak" if mult <= 0.85 else "average"


def train(path: Path = MODEL_PATH, log=print) -> Path:
    import joblib
    import sklearn

    from trader import meta
    log("building training signals from the research data ...")
    cand = meta.candidates("main", SLEEVES)
    tr = cand[cand.label.notna()]
    model = meta._model().fit(tr[meta.FEATURES], tr.label)
    p = model.predict_proba(tr[meta.FEATURES])[:, 1]
    art = {"model": model, "p_med": float(np.median(p)), "features": list(meta.FEATURES),
           "sklearn": sklearn.__version__, "trained_through": str(pd.to_datetime(tr.exit_time, utc=True).max()),
           "trades": int(len(tr)), "win_rate": float(tr.label.mean()), "params": meta.MODEL_PARAMS}
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(art, path, compress=3)
    log(f"saved {path} ({path.stat().st_size // 1024} KB): {len(tr)} trades through {art['trained_through'][:10]}")
    return path


class Sizer:
    """Loaded once by the engine. `available` is False if the file or scikit-learn is missing or mismatched;
    the engine then runs exactly as before."""

    def __init__(self, path: Path = MODEL_PATH):
        self.available, self.error, self.info = False, "", {}
        try:
            import joblib
            import sklearn
            art = joblib.load(path)
            if art["sklearn"] != sklearn.__version__:
                raise RuntimeError(f"model trained with scikit-learn {art['sklearn']}, server has {sklearn.__version__}")
            self.model, self.p_med, self.features = art["model"], art["p_med"], art["features"]
            self.info = {k: art[k] for k in ("trained_through", "trades", "win_rate", "sklearn")}
            self.available = True
        except Exception as e:                                      # no file, no sklearn, version mismatch
            self.error = f"{type(e).__name__}: {e}"

    def scores(self, bars: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Probability and size multiplier for every entry signal of the five levels on these bars."""
        from trader import meta
        cand = meta.candidates("live", SLEEVES, fr=bars)
        if cand.empty:
            return cand
        p = self.model.predict_proba(cand[self.features])[:, 1]
        return cand.assign(p=p, mult=np.clip(p / self.p_med, LO, HI))

    @staticmethod
    def maps(scored: pd.DataFrame) -> dict:
        """{(asset, n_entry): Series of size multipliers by signal bar}."""
        if scored.empty:
            return {}
        return {(a, int(n)): g.mult[~g.index.duplicated(keep="last")] for (a, n), g in scored.groupby(["asset", "n_entry"])}
