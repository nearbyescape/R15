import numpy as np
import pandas as pd
import httpx

from app.api import market as market_api
from app.core.levels import levels, swing_points
from app.market.binance import BinanceMarketData

from .test_api import client, login  # noqa: F401 - fixture


def zigzag(n=200, lo=100.0, hi=110.0, period=20):
    """Price bouncing between a floor near `lo` and a ceiling near `hi`."""
    t = pd.date_range("2026-01-01", periods=n, freq="1h", tz="UTC")
    x = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.arange(n) * 2 * np.pi / period))
    return pd.DataFrame({"ts": t, "open": x, "high": x + 0.2, "low": x - 0.2, "close": x, "volume": 1.0})


def test_levels_find_the_range():
    df = zigzag()
    df.loc[df.index[-1], ["open", "high", "low", "close"]] = [105, 105.2, 104.8, 105]
    lv = levels(df)
    assert lv["price"] == 105
    assert lv["resistance"] and abs(lv["resistance"][0]["price"] - 110.2) < 0.3 and lv["resistance"][0]["touches"] >= 5
    assert lv["support"] and abs(lv["support"][0]["price"] - 99.8) < 0.3
    assert all(p["price"] > 105 for p in lv["resistance"]) and all(p["price"] < 105 for p in lv["support"])
    assert len(swing_points(df)) > 10
    assert levels(df.head(5)) == {"price": df.close.iloc[4], "support": [], "resistance": []}


def fake_market():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        q = request.url.params
        calls.append((q["symbol"], q["interval"]))
        df = zigzag(int(q.get("limit", 300)))
        step = {"15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}[q["interval"]] * 1000
        rows = [[i * step, str(r.open), str(r.high), str(r.low), str(r.close), "1", i * step + step - 1, "1", 1, "1",
                 "1", "0"] for i, r in enumerate(df.itertuples())]
        return httpx.Response(200, json=rows)
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    m = BinanceMarketData(["https://fapi.test"], "futures", client=http)
    return m, calls


async def test_klines_and_levels_api(client):  # noqa: F811
    m, calls = fake_market()
    market_api.set_market(m)
    try:
        for tf in ("15m", "30m", "1h", "4h", "1d"):
            rows = (await client.get("/api/klines", params={"symbol": "btcusdt", "interval": tf, "limit": 100})).json()
            assert len(rows) == 100 and set(rows[0]) == {"t", "o", "h", "l", "c", "v"} and rows[0]["t"] < rows[1]["t"]
        n = len(calls)
        await client.get("/api/klines", params={"symbol": "BTCUSDT", "interval": "1h", "limit": 100})
        assert len(calls) == n  # cached
        for limit in (10, 57, 333, 1000):  # any limit is served from the same cached fetch
            q = {"symbol": "BTCUSDT", "interval": "1h", "limit": limit}
            rows = (await client.get("/api/klines", params=q)).json()
            assert len(rows) == limit
        assert len(calls) == n
        too_many = {"symbol": "BTCUSDT", "interval": "1h", "limit": 5000}
        assert (await client.get("/api/klines", params=too_many)).status_code == 422
        lv_calls = len(calls)
        assert (await client.get("/api/klines", params={"symbol": "BTCUSDT", "interval": "2h"})).status_code == 422
        assert (await client.get("/api/klines", params={"symbol": "XYZUSDT", "interval": "1h"})).status_code == 404
        lv = (await client.get("/api/levels", params={"symbol": "BTCUSDT"})).json()
        assert list(lv["timeframes"]) == ["1d", "4h", "1h", "30m", "15m"]
        assert all({"price", "support", "resistance"} <= set(v) for v in lv["timeframes"].values())
        assert len(calls) == lv_calls  # levels reuse the cached candles of every timeframe
    finally:
        market_api.set_market(None)
