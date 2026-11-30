"""Market data for the live engine.

Primary: Binance USD-M futures REST (fapi.binance.com) — closed 4h bars (crypto) and 1h bars resampled to
4h after the CME-session filter (metals), plus Deribit DVOL and the CBOE GVZ for implied-vol sizing.
Fallback: the public Binance archive (data.binance.vision, lags about one day). This keeps the engine
working where the live API is geo-restricted, e.g. in a development container.
"""
from __future__ import annotations

import time

import httpx
import numpy as np
import pandas as pd

from trader.data import cme_open, download_binance, download_implied_vol, load_implied_vol, resample
from trader.live.activity import ActivityLog
from trader.live.system import ASSETS, BAR_HOURS, PAPER_START, SYMBOLS

WARMUP_DAYS = 60          # EMA200 on 4h bars needs ~34 days; Donchian-100 ~17 days

FAPI = "https://fapi.binance.com/fapi/v1/klines"
CME_ASSETS = {"GOLD", "SILVER"}


def _klines_to_df(rows: list) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=list(range(12)))
    out = pd.DataFrame({k: pd.to_numeric(df[i + 1]) for i, k in enumerate(["open", "high", "low", "close", "volume"])})
    out.index = pd.to_datetime(df[0].astype("int64"), unit="ms", utc=True)
    out.index.name = "time"
    return out


class MarketData:
    def __init__(self, log: ActivityLog):
        self.log = log
        self.client = httpx.Client(timeout=10.0, headers={"User-Agent": "koroux/1.0"})
        self.source = "unknown"
        self._iv_at = 0.0

    # ---------------------------------------------------------------------------------- REST
    def _fapi(self, symbol: str, interval: str) -> pd.DataFrame:
        step_ms = {"1h": 3_600_000, "4h": 14_400_000}[interval]
        # Always from before PAPER_START, so every cycle replays the paper account from the same start
        # (a rolling window would eventually overtake it and make positions drift between cycles).
        start = int((pd.Timestamp(PAPER_START, tz="UTC") - pd.Timedelta(days=WARMUP_DAYS)).timestamp() * 1000)
        frames, cursor = [], start
        while True:
            r = self.client.get(FAPI, params={"symbol": symbol, "interval": interval, "startTime": cursor, "limit": 1500})
            r.raise_for_status()
            rows = r.json()
            if not rows:
                break
            frames.append(_klines_to_df(rows))
            cursor = int(rows[-1][0]) + step_ms
            if len(rows) < 1500:
                break
        df = pd.concat(frames)
        return df[~df.index.duplicated(keep="last")].sort_index()

    def _archive(self, symbol: str) -> pd.DataFrame:
        return download_binance(symbol, "15m")

    # ---------------------------------------------------------------------------------- bars
    def bars(self, asset: str, now: pd.Timestamp | None = None) -> pd.DataFrame:
        """Closed 4h bars for an asset (the bar still forming is dropped)."""
        sym = SYMBOLS[asset]
        now = now or pd.Timestamp.now(tz="UTC")
        t = time.perf_counter()
        try:
            raw = self._fapi(sym, "1h" if asset in CME_ASSETS else "4h")
            src = "binance-futures-live"
        except Exception as e:                                   # geo-blocked, offline, rate limited...
            self.log.emit("data.fallback", f"{sym}: live API unavailable ({type(e).__name__}); using public archive",
                          asset, level="warn")
            raw = self._archive(sym)
            src = "binance-archive"
        fetch_ms = (time.perf_counter() - t) * 1000
        if asset in CME_ASSETS:
            raw = raw[cme_open(raw.index)]
            df = resample(raw, "4h")
        elif src == "binance-archive":
            df = resample(raw, "4h")
        else:
            df = raw
        df = df[df.index + pd.Timedelta(hours=BAR_HOURS) <= now]          # closed bars only
        self.source = src
        self.log.emit("data.fetch", f"{sym}: {len(df)} closed 4h bars, last close {df.close.iloc[-1]:,.2f} "
                      f"at {df.index[-1] + pd.Timedelta(hours=BAR_HOURS):%Y-%m-%d %H:%M} UTC", asset, fetch_ms,
                      data={"source": src, "bars": len(df)})
        return df

    def all_bars(self) -> dict[str, pd.DataFrame]:
        return {a: self.bars(a) for a in ASSETS}

    # ---------------------------------------------------------------------------------- implied vol
    def implied_vol(self) -> pd.DataFrame:
        if time.time() - self._iv_at > 6 * 3600:
            t = time.perf_counter()
            try:
                iv = download_implied_vol()
                self._iv_at = time.time()
                self.log.emit("data.iv", f"implied vol refreshed: DVOL BTC {iv['BTC'].dropna().iloc[-1]:.1f}, "
                              f"ETH {iv['ETH'].dropna().iloc[-1]:.1f}, GVZ {iv['GOLD'].dropna().iloc[-1]:.1f}",
                              duration_ms=(time.perf_counter() - t) * 1000)
                return iv
            except Exception as e:
                self.log.emit("data.iv", f"implied vol refresh failed ({type(e).__name__}); using cache", level="warn")
        return load_implied_vol()

    def iv_multipliers(self) -> dict:
        iv = self.implied_vol()
        out = {}
        for asset, col in (("BTC", "BTC"), ("ETH", "ETH"), ("GOLD", "GOLD"), ("SILVER", "GOLD")):
            s = iv[col].dropna()
            out[asset] = (s.rolling(365, min_periods=120).median() / s).clip(0.5, 2.0).shift(1).dropna()
        return out


def finite(x) -> float | None:
    return float(x) if x is not None and np.isfinite(x) else None
