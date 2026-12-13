"""Chart data straight from the exchange: candles on any of the chart's timeframes and support /
resistance levels per timeframe. Cached briefly so many open dashboards cost Binance one request."""

from __future__ import annotations

import asyncio
import time

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import Settings, get_settings
from ..core.levels import levels as find_levels
from ..market.binance import BinanceMarketData
from . import auth

router = APIRouter(prefix="/api", dependencies=[Depends(auth.require_site_access)])
TIMEFRAMES = ("15m", "30m", "1h", "4h", "1d")
LEVEL_TIMEFRAMES = ("1d", "4h", "1h", "30m", "15m")
TTL = {"15m": 15, "30m": 20, "1h": 30, "4h": 60, "1d": 120}
FETCH = 1000  # always fetched in full: the cache is one entry per (symbol, timeframe), whatever a client asks
_cache: dict[tuple, tuple[float, object]] = {}  # bounded: keys are validated symbols x fixed timeframes
_market: BinanceMarketData | None = None
_locks: dict[tuple, asyncio.Lock] = {}


def _lock(key: tuple) -> asyncio.Lock:
    return _locks.setdefault(key, asyncio.Lock())


def set_market(market: BinanceMarketData | None) -> None:
    """Tests inject a market; production builds one from the settings on first use."""
    global _market
    _market = market
    _cache.clear()


def market(settings: Settings) -> BinanceMarketData:
    global _market
    if _market is None:
        kind = "spot" if settings.market_data_source == "binance_spot" else "futures"
        urls = settings.binance_spot_urls if kind == "spot" else settings.binance_futures_urls
        # paced: chart traffic shares the server's IP (and Binance's weight limit) with the live engine
        _market = BinanceMarketData([u.strip() for u in urls.split(",") if u.strip()], kind, min_interval=0.2)
    return _market


def _symbol(symbol: str, settings: Settings) -> str:
    sym = symbol.upper()
    if sym not in set(settings.symbols) | {"BTCUSDT"}:
        raise HTTPException(404, "unknown symbol")
    return sym


async def candles(settings: Settings, symbol: str, interval: str, limit: int = FETCH) -> pd.DataFrame:
    """The last `limit` candles; one cached fetch per symbol and timeframe, one fetch in flight at a time."""
    key = ("k", symbol, interval)
    hit = _cache.get(key)
    if not (hit and hit[0] > time.monotonic()):
        async with _lock(key):
            hit = _cache.get(key)  # another request may have refreshed it while this one waited
            if not (hit and hit[0] > time.monotonic()):
                try:
                    rows = await market(settings).klines(symbol, interval, limit=FETCH)
                except Exception as exc:  # noqa: BLE001
                    if not hit:
                        raise HTTPException(502, f"market data unavailable: {exc.__class__.__name__}") from None
                    # stale beats nothing while the exchange hiccups
                else:
                    df = pd.DataFrame([{"ts": k.open_time, "open": k.open, "high": k.high, "low": k.low,
                                        "close": k.close, "volume": k.volume} for k in rows])
                    hit = (time.monotonic() + TTL[interval], df)
                    _cache[key] = hit
    return hit[1].tail(limit).reset_index(drop=True)


@router.get("/klines")
async def klines(symbol: str, interval: str = Query("4h"), limit: int = Query(500, ge=10, le=FETCH),
                 settings: Settings = Depends(get_settings)):
    if interval not in TIMEFRAMES:
        raise HTTPException(422, f"interval: one of {', '.join(TIMEFRAMES)}")
    df = await candles(settings, _symbol(symbol, settings), interval, limit)
    return [{"t": int(pd.Timestamp(r.ts).timestamp()), "o": r.open, "h": r.high, "l": r.low, "c": r.close,
             "v": r.volume} for r in df.itertuples()]


@router.get("/levels")
async def levels(symbol: str, settings: Settings = Depends(get_settings)):
    """Nearest support and resistance on 1D, 4H, 1H, 30m and 15m."""
    sym = _symbol(symbol, settings)
    key = ("lv", sym)
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    frames = await asyncio.gather(*(candles(settings, sym, tf, 300) for tf in LEVEL_TIMEFRAMES))
    out = {"symbol": sym, "timeframes": {tf: find_levels(df) for tf, df in zip(LEVEL_TIMEFRAMES, frames, strict=True)}}
    _cache[key] = (time.monotonic() + 30, out)
    return out
