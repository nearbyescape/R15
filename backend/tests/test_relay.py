from trader.live.relay import PER_SYMBOL_PER_BATCH, TradeRelay


def test_relay_batches_and_caps_bursts():
    r = TradeRelay(["BTCUSDT", "ETHUSDT"], lambda m: None)
    assert r.flush() is None
    for i in range(30):
        r.add({"e": "aggTrade", "s": "BTCUSDT", "p": str(100 + i), "q": "1", "T": i, "E": i, "a": i})
    r.add({"e": "aggTrade", "s": "ETHUSDT", "p": "5", "q": "2", "T": 9, "E": 9, "a": 1})
    r.add({"e": "kline"})                                         # ignored
    m = r.flush()
    btc = [t for t in m["t"] if t[0] == "BTCUSDT"]
    assert len(btc) == PER_SYMBOL_PER_BATCH and btc[-1][1] == 129.0          # the newest trades survive
    assert [t for t in m["t"] if t[0] == "ETHUSDT"] == [["ETHUSDT", 5.0, 2.0, 9, 9, 1]]
    assert r.flush() is None and r.count == 31


def test_relay_reads_a_live_stream_and_publishes_batches():
    import asyncio
    import json
    from websockets.asyncio.server import serve

    got = []

    async def fake_binance(ws):
        assert "btcusdt@aggTrade" in ws.request.path
        for i in range(3):
            await ws.send(json.dumps({"stream": "btcusdt@aggTrade", "data": {"e": "aggTrade", "s": "BTCUSDT", "p": "1.5",
                                                                               "q": "2", "T": i, "E": i, "a": i}}))
        await asyncio.sleep(1)

    async def main():
        async with serve(fake_binance, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            r = TradeRelay(["BTCUSDT"], got.append, url=f"ws://127.0.0.1:{port}/stream", every=0.05)
            tasks = [asyncio.create_task(r.run()), asyncio.create_task(r.pump())]
            for _ in range(40):
                await asyncio.sleep(0.05)
                if sum(len(m["t"]) for m in got) >= 3:
                    break
            assert r.connected
            for t in tasks:
                t.cancel()

    asyncio.run(main())
    assert [t[5] for m in got for t in m["t"]] == [0, 1, 2]
