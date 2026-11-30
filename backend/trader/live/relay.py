"""Live trade relay: Binance USD-M futures aggTrades -> KorouX clients, through the server's own WebSocket.

Phones and browsers also connect to Binance directly, but many networks block or throttle Binance's stream
hosts. The server (which reaches Binance) forwards every trade in small batches (every 50 ms), so the app's
prices, ticks chart and candles stay live either way. Clients de-duplicate by Binance's aggregate trade id,
so whichever path delivers a trade first wins.
"""
from __future__ import annotations

import asyncio
import json
import time
from typing import Callable

# Binance split the USD-M futures WebSocket into /public, /market and /private routes; the legacy root paths
# (/ws, /stream) still accept connections but send nothing. aggTrade and klines live under /market.
FSTREAM = "wss://fstream.binance.com/market/stream"
PER_SYMBOL_PER_BATCH = 12          # cap per 50 ms batch; quiet markets send everything, bursts keep the newest


class TradeRelay:
    def __init__(self, symbols: list[str], publish: Callable[[dict], None], log=None, url: str = FSTREAM,
                 every: float = 0.05):
        self.symbols, self.publish, self.log, self.url, self.every = symbols, publish, log, url, every
        self.buf: dict[str, list] = {}
        self.connected = False
        self.last_trade = 0.0
        self.count = 0

    def add(self, d: dict) -> None:
        """One Binance aggTrade -> [symbol, price, qty, trade time ms, event time ms, aggregate id]."""
        if d.get("e") != "aggTrade":
            return
        self.buf.setdefault(d["s"], []).append([d["s"], float(d["p"]), float(d["q"]), int(d["T"]), int(d["E"]), int(d["a"])])
        self.last_trade = time.time()
        self.count += 1

    def flush(self) -> dict | None:
        if not self.buf:
            return None
        out = [t for trades in self.buf.values() for t in trades[-PER_SYMBOL_PER_BATCH:]]
        self.buf = {}
        return {"type": "trades", "t": out}

    async def run(self) -> None:
        from websockets.asyncio.client import connect
        streams = "/".join(f"{s.lower()}@aggTrade" for s in self.symbols)
        backoff, failures = 1.0, 0
        while True:
            try:
                async with connect(f"{self.url}?streams={streams}", open_timeout=10, ping_interval=20, max_size=2 ** 20) as ws:
                    self.connected, backoff = True, 1.0
                    if self.log and failures:
                        self.log.emit("relay", "live trade relay reconnected to Binance futures")
                    failures = 0
                    async for raw in ws:
                        msg = json.loads(raw)
                        self.add(msg.get("data") or msg)
            except asyncio.CancelledError:
                raise
            except Exception as e:                                   # network, geo-block, Binance maintenance
                failures += 1
                if self.log and failures in (1, 10, 100):
                    self.log.emit("relay", f"live trade relay: Binance stream unavailable ({type(e).__name__}); retrying",
                                  level="warn")
            self.connected = False
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 30.0)

    async def pump(self) -> None:
        while True:
            await asyncio.sleep(self.every)
            msg = self.flush()
            if msg:
                self.publish(msg)
