"""Historical OHLCV download and caching.

Sources
- Binance public archive (data.binance.vision): USD-M perpetual futures klines.
  Monthly zips for completed months, daily zips for the current month.
- Yahoo Finance chart API: 1h bars (last ~730 days) of the underlying commodity
  futures, used as a longer-history research proxy for GOLD / SILVER / OIL.
"""
from __future__ import annotations

import io
import re
import zipfile
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

from trader.config import DATA_DIR, INSTRUMENTS

ARCHIVE = "https://data.binance.vision"
S3_LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
COLS = ["open", "high", "low", "close", "volume"]
HEADERS = {"User-Agent": "Mozilla/5.0 (research-client)"}

_session = requests.Session()
_session.headers.update(HEADERS)


def _cache_path(source: str, symbol: str, interval: str):
    safe = re.sub(r"[^A-Za-z0-9]", "_", symbol)
    return DATA_DIR / source / f"{safe}-{interval}.parquet"


def _parse_kline_csv(raw: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(raw), header=None)
    if not str(df.iloc[0, 0]).isdigit():          # newer files carry a header row
        df = df.iloc[1:]
    ts = pd.to_numeric(df[0])
    unit = "us" if ts.iloc[0] > 1e14 else "ms"    # spot switched to microseconds in 2025
    out = pd.DataFrame(
        {c: pd.to_numeric(df[i + 1]) for i, c in enumerate(COLS)}
    )
    out.index = pd.to_datetime(ts.values, unit=unit, utc=True)
    out.index.name = "time"
    return out


def _fetch_zip(url: str) -> pd.DataFrame | None:
    r = _session.get(url, timeout=60)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        return _parse_kline_csv(z.read(z.namelist()[0]))


def _list_monthly(symbol: str, interval: str, market: str = "futures/um") -> list[str]:
    prefix = f"data/{market}/monthly/klines/{symbol}/{interval}/"
    r = _session.get(S3_LIST, params={"delimiter": "/", "prefix": prefix}, timeout=60)
    r.raise_for_status()
    return sorted(re.findall(r"<Key>([^<]+\.zip)</Key>", r.text))


def download_binance(symbol: str, interval: str = "15m", refresh: bool = False,
                     market: str = "futures/um") -> pd.DataFrame:
    """Download (incrementally) Binance klines into a parquet cache.
    market: "futures/um" (USD-M perpetuals, default) or "spot"."""
    path = _cache_path("binance" if market == "futures/um" else "binance_spot", symbol, interval)
    cached = pd.read_parquet(path) if path.exists() and not refresh else None
    have_until = cached.index[-1] if cached is not None and len(cached) else None

    frames = [cached] if cached is not None else []
    last_month_end = None
    for key in _list_monthly(symbol, interval, market):
        ym = re.search(r"(\d{4})-(\d{2})\.zip$", key)
        y, m = int(ym.group(1)), int(ym.group(2))
        month_end = (datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc))
        last_month_end = month_end
        if have_until is not None and month_end <= have_until:
            continue
        df = _fetch_zip(f"{ARCHIVE}/{key}")
        if df is not None:
            frames.append(df)

    # Daily files for the days after the last complete month (archive lags ~1 day).
    start = last_month_end.date() if last_month_end else date.today() - timedelta(days=40)
    if have_until is not None:
        start = max(start, have_until.date())
    d = start
    today = datetime.now(timezone.utc).date()
    while d < today:
        url = (f"{ARCHIVE}/data/{market}/daily/klines/{symbol}/{interval}/"
               f"{symbol}-{interval}-{d.isoformat()}.zip")
        df = _fetch_zip(url)
        if df is not None:
            frames.append(df)
        d += timedelta(days=1)

    if not frames:
        raise RuntimeError(f"No Binance data found for {symbol} {interval}")
    out = pd.concat(frames)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path)
    return out


def download_yahoo(symbol: str, interval: str = "1h") -> pd.DataFrame:
    """Download the longest available Yahoo history for an interval (1h -> ~730 days)."""
    if interval == "1h":
        params = {"range": "730d", "interval": "1h"}
    else:   # explicit dates: range=max silently downgrades to monthly bars
        params = {"period1": 946684800, "period2": int(datetime.now(timezone.utc).timestamp()),
                  "interval": "1d"}
    r = _session.get(YAHOO.format(sym=symbol), params=params, timeout=60)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    out = pd.DataFrame({c: q[c] for c in COLS},
                       index=pd.to_datetime(res["timestamp"], unit="s", utc=True))
    out.index.name = "time"
    out = out.dropna()
    out = out[(out[["open", "high", "low", "close"]] > 0).all(axis=1)]

    path = _cache_path("yahoo", symbol, interval)
    if path.exists():                              # keep history beyond Yahoo's window
        out = pd.concat([pd.read_parquet(path), out])
        out = out[~out.index.duplicated(keep="last")].sort_index()
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path)
    return out


def load(source: str, symbol: str, interval: str) -> pd.DataFrame:
    path = _cache_path(source, symbol, interval)
    if not path.exists():
        raise FileNotFoundError(f"{path} missing - run `python -m trader download` first")
    return pd.read_parquet(path)


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Aggregate OHLCV bars to a coarser timeframe, e.g. '1h', '4h'."""
    rule = rule.replace("m", "min") if rule.endswith("m") else rule
    out = df.resample(rule, origin="epoch", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    return out.dropna()


def cme_open(index: pd.DatetimeIndex) -> np.ndarray:
    """True while CME metals/energy futures trade (approx., UTC): Sunday 23:00 -> Friday 21:00,
    excluding the daily 21:00-22:00 maintenance break. Binance perps keep quoting on weekends,
    but with the underlying closed those bars are thin and distort indicators."""
    wd, hr = index.day_of_week, index.hour
    closed = (wd == 5) | ((wd == 6) & (hr < 23)) | ((wd == 4) & (hr >= 21)) | (hr == 21)
    return ~np.asarray(closed)


def load_timeframe(instrument: str, source: str, timeframe: str) -> pd.DataFrame:
    inst = INSTRUMENTS[instrument]
    if source == "binance":
        base = load("binance", inst.binance_symbol, "15m")
        if inst.session == "cme":
            base = base[cme_open(base.index)]
        return base if timeframe == "15m" else resample(base, timeframe)
    if source == "yahoo":
        if timeframe == "15m":
            raise ValueError("Yahoo proxy has 1h bars only")
        base = load("yahoo", inst.yahoo_proxy, "1h")
        return base if timeframe == "1h" else resample(base, timeframe)
    raise ValueError(source)


def download_all(instruments: list[str] | None = None, log=print) -> None:
    for key in instruments or INSTRUMENTS:
        inst = INSTRUMENTS[key]
        df = download_binance(inst.binance_symbol, "15m")
        log(f"{key:6s} binance {inst.binance_symbol:8s} 15m  {len(df):>7d} bars  "
            f"{df.index[0]:%Y-%m-%d} -> {df.index[-1]:%Y-%m-%d %H:%M}")
        if inst.yahoo_proxy:
            dy = download_yahoo(inst.yahoo_proxy, "1h")
            log(f"{key:6s} yahoo   {inst.yahoo_proxy:8s} 1h   {len(dy):>7d} bars  "
                f"{dy.index[0]:%Y-%m-%d} -> {dy.index[-1]:%Y-%m-%d %H:%M}")


def download_funding(symbol: str) -> pd.Series:
    """Binance USD-M funding-rate history (one value per 8h settlement) from the public archive."""
    prefix = f"data/futures/um/monthly/fundingRate/{symbol}/"
    r = _session.get(S3_LIST, params={"delimiter": "/", "prefix": prefix}, timeout=60)
    r.raise_for_status()
    frames = []
    for key in sorted(re.findall(r"<Key>([^<]+\.zip)</Key>", r.text)):
        z = _session.get(f"{ARCHIVE}/{key}", timeout=60)
        z.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
            df = pd.read_csv(zf.open(zf.namelist()[0]))
        frames.append(df)
    df = pd.concat(frames)
    out = pd.Series(pd.to_numeric(df["last_funding_rate"]).values,
                    index=pd.to_datetime(pd.to_numeric(df["calc_time"]), unit="ms", utc=True),
                    name="funding")
    out = out[~out.index.duplicated()].sort_index()
    path = DATA_DIR / "binance" / f"{symbol}-funding.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_frame().to_parquet(path)
    return out


def load_funding(instrument: str) -> pd.Series:
    sym = INSTRUMENTS[instrument].binance_symbol
    return pd.read_parquet(DATA_DIR / "binance" / f"{sym}-funding.parquet")["funding"]


def download_implied_vol() -> pd.DataFrame:
    """Daily implied-volatility indices: Deribit DVOL (BTC, ETH) and CBOE GVZ (gold, via Yahoo)."""
    out = {}
    for cur in ("BTC", "ETH"):
        rows, end = [], int(datetime.now(timezone.utc).timestamp() * 1000)
        start = int(datetime(2021, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        while end > start:
            r = _session.get("https://www.deribit.com/api/v2/public/get_volatility_index_data",
                             params={"currency": cur, "start_timestamp": start, "end_timestamp": end,
                                     "resolution": "1D"}, timeout=60)
            r.raise_for_status()
            data = r.json()["result"]["data"]
            if not data:
                break
            rows += data
            first = min(d[0] for d in data)
            if first <= start or len(data) < 2:
                break
            end = first - 1
        s = pd.Series({pd.Timestamp(d[0], unit="ms", tz="UTC"): d[4] for d in rows}).sort_index()
        out[cur] = s[~s.index.duplicated()]
    gvz = download_yahoo("^GVZ", "1d")            # CBOE gold volatility index (same series as FRED GVZCLS)
    out["GOLD"] = gvz["close"]
    df = pd.DataFrame(out)
    path = DATA_DIR / "implied_vol.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df


def load_implied_vol() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "implied_vol.parquet")
