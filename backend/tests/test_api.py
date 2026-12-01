import os
import re
import tempfile

os.environ["KX_SCHEDULER"] = "0"
os.environ["KX_RELAY"] = "0"
os.environ["KX_DB"] = tempfile.mktemp(suffix=".db")
os.environ["KX_WEB_DIR"] = "/nonexistent"

from fastapi.testclient import TestClient  # noqa: E402

from trader.live import api  # noqa: E402
from trader.live.auth import COOKIE, SESSION_SECONDS  # noqa: E402

import pytest  # noqa: E402

api.auth.create_user("boss", "supersecret1", "super_admin")


@pytest.fixture(autouse=True)
def _no_captcha_throttle():
    """Most tests fetch many captchas; the throttle itself is tested separately."""
    api.captcha_throttle.max = 10**6
    yield
    api.captcha_throttle.max = 20
    api.captcha_throttle.success("ip:testclient")


def _solve(c):
    cap = c.get("/api/auth/captcha").json()
    return cap["id"], api.captcha._items[cap["id"]][0]           # test peeks at the stored answer


def _login(c, user="boss", pw="supersecret1", ready=True):
    cid, ans = _solve(c)
    return c.post("/api/auth/login", json={"username": user, "password": pw, "captcha_id": cid, "captcha": ans, "ready": ready})


def test_everything_private_until_login():
    with TestClient(api.app) as c:
        assert c.get("/api/health").json()["ok"]
        for path in ("/api/overview", "/api/signals", "/api/positions", "/api/chart/BTC", "/api/activity", "/api/auth/me"):
            assert c.get(path).status_code == 401, path


def test_login_needs_ready_checkbox_captcha_and_password():
    with TestClient(api.app) as c:
        assert _login(c, ready=False).status_code == 400
        cid, _ = _solve(c)
        bad = c.post("/api/auth/login", json={"username": "boss", "password": "supersecret1", "captcha_id": cid, "captcha": "WRONG", "ready": True})
        assert bad.status_code == 400
        assert _login(c, pw="nope-nope").status_code == 401
        r = _login(c)
        assert r.status_code == 200
        cookie = r.headers["set-cookie"]
        assert COOKIE in cookie and "HttpOnly" in cookie and f"Max-Age={SESSION_SECONDS}" in cookie
        assert SESSION_SECONDS >= 7 * 86400
        assert c.get("/api/auth/me").json()["role"] == "super_admin"
        api.limiter.success("user:boss", "ip:testclient")


def test_invite_flow_and_bearer_token_for_mobile():
    with TestClient(api.app) as c:
        _login(c)
        code = c.post("/api/admin/invites", json={"note": "friend"}).json()["code"]
        assert re.match(r"^KX-\w{4}-\w{4}-\w{4}$", code)
    with TestClient(api.app) as c2:
        cid, ans = _solve(c2)
        assert c2.post("/api/auth/join", json={"code": code, "username": "friend", "password": "friendpass1", "captcha_id": cid, "captcha": ans}).json()["ok"]
        cid, ans = _solve(c2)
        reuse = c2.post("/api/auth/join", json={"code": code, "username": "friend2", "password": "friendpass1", "captcha_id": cid, "captcha": ans})
        assert reuse.status_code == 400
        token = _login(c2, "friend", "friendpass1").json()["token"]
    with TestClient(api.app) as c3:
        h = {"Authorization": f"Bearer {token}"}
        assert c3.get("/api/auth/me", headers=h).json()["username"] == "friend"
        assert c3.get("/api/admin/users", headers=h).status_code == 403
        assert c3.put("/api/settings", json={"risk_level": "aggressive"}, headers=h).status_code == 403
        assert c3.put("/api/settings", json={"equity": 25000}, headers=h).json()["equity"] == 25000


def test_rate_limit_locks_after_five_failures():
    with TestClient(api.app) as c:
        for _ in range(5):
            _login(c, user="ghost", pw="whatever1")
        assert _login(c, user="ghost", pw="whatever1").status_code == 429
        api.limiter.success("user:ghost", "ip:testclient")


def test_websocket_requires_session():
    with TestClient(api.app) as c:
        with c.websocket_connect("/ws") as ws:
            try:
                ws.receive_json()
                assert False, "unauthenticated socket should be closed"
            except Exception:
                pass
        token = _login(c).json()["token"]
        with c.websocket_connect(f"/ws?token={token}") as ws:
            assert ws.receive_json()["type"] == "hello"
            api.log.emit("test", "hello from test")
            assert ws.receive_json()["event"]["message"] == "hello from test"


def test_chart_warming_up_and_unknown_asset():
    with TestClient(api.app) as c:
        _login(c)
        api.engine.charts = {}
        assert c.get("/api/chart/DOGE").status_code == 404
        assert c.get("/api/chart/BTC").status_code == 503


def test_backup_command(tmp_path):
    import sqlite3
    from trader.live import admin
    out = tmp_path / "b.db"
    admin.main(["backup", str(out)])
    assert sqlite3.connect(out).execute("SELECT count(*) FROM users").fetchone()[0] >= 1


def test_security_headers_on_every_response():
    with TestClient(api.app) as c:
        for path in ("/api/health", "/api/overview"):
            h = c.get(path).headers
            assert h["x-frame-options"] == "DENY" and h["x-content-type-options"] == "nosniff"
            assert "frame-ancestors 'none'" in h["content-security-policy"]
            assert h["cache-control"] == "no-store"


def test_wrong_captcha_cannot_lock_a_username():
    with TestClient(api.app) as c:
        for _ in range(6):
            c.post("/api/auth/login", json={"username": "boss", "password": "x", "captcha_id": "nope", "captcha": "AAAAA", "ready": True})
        assert api.limiter.locked("user:boss") == 0          # the account itself is never locked by captcha noise
        assert api.limiter.locked("ip:testclient") > 0        # the noisy client is
        api.limiter.success("ip:testclient")


def test_test_alert_reaches_only_the_caller(monkeypatch):
    sent = []

    class _Resp:
        def raise_for_status(self): pass
        def json(self): return {"data": [{"status": "ok"}]}

    monkeypatch.setattr(api.push.client, "post", lambda url, json, headers: sent.extend(json) or _Resp())
    api.store.add_token("ExponentPushToken[boss]", "ios", 1, "boss")
    api.store.add_token("ExponentPushToken[other]", "android", 1, "someone-else")
    with TestClient(api.app) as c:
        _login(c)
        assert c.post("/api/push/test").json()["ok"]
    assert [m["to"] for m in sent] == ["ExponentPushToken[boss]"]
    api.store.disable_token("ExponentPushToken[boss]")
    api.store.disable_token("ExponentPushToken[other]")


def test_sign_ins_stay_out_of_the_shared_activity_feed():
    with TestClient(api.app) as c:
        _login(c)
        shared = " ".join(e["message"] for e in c.get("/api/activity?limit=2000").json())
        assert "signed in" not in shared
        admin = " ".join(e["message"] for e in c.get("/api/admin/activity").json())
        assert "boss signed in" in admin


def test_captcha_issuance_is_throttled_per_ip():
    api.captcha_throttle.max = 20
    with TestClient(api.app) as c:
        codes = [c.get("/api/auth/captcha").status_code for _ in range(22)]
    assert codes[:20] == [200] * 20 and codes[-1] == 429


def test_signals_catch_up_after_id():
    ids = [api.store.add_event({"ts": i, "type": "ORDER", "asset": "BTC", "label": f"BTC:{i}", "title": "t", "body": "b"})["id"]
           for i in range(3)]
    with TestClient(api.app) as c:
        _login(c)
        got = [e["id"] for e in c.get(f"/api/signals?after_id={ids[0]}").json()]
        assert got == [ids[2], ids[1]]                       # newest first, only newer than ids[0]


def test_phone_signals_only_socket_gets_signals_not_chatter():
    with TestClient(api.app) as c:
        token = _login(c).json()["token"]
        with c.websocket_connect(f"/ws?token={token}&mode=signals") as ws:
            hello = ws.receive_json()
            assert hello["type"] == "hello" and "last_id" in hello and "activity" not in hello
            api.log.emit("test", "chatter the phone should not receive")
            api.hub.publish({"type": "signal", "event": {"id": 99, "type": "TEST", "title": "t", "body": "b"}})
            assert ws.receive_json()["type"] == "signal"


def test_live_candles_proxy_cache_and_fallback(monkeypatch):
    calls = []

    async def fake(symbol, interval, limit):
        calls.append((symbol, interval, limit))
        return [[1_700_000_000_000, "1", "2", "0.5", "1.5", "10"], [1_700_000_060_000, "1.5", "1.8", "1.4", "1.7", "3"]]

    monkeypatch.setattr(api, "fetch_klines", fake)
    api._candles.clear()
    with TestClient(api.app) as c:
        assert c.get("/api/candles/BTC?interval=1m").status_code == 401
        _login(c)
        r = c.get("/api/candles/btc?interval=1m").json()
        assert r["source"] == "binance-futures-live" and r["candles"][-1] == {
            "time": 1_700_000_060, "open": 1.5, "high": 1.8, "low": 1.4, "close": 1.7}
        c.get("/api/candles/BTC?interval=1m")
        assert calls == [("BTCUSDT", "1m", 300)]                     # second screen served from the cache
        assert c.get("/api/candles/BTC?interval=2h").status_code == 400
        assert c.get("/api/candles/DOGE").status_code == 404

        async def down(*a):
            raise RuntimeError("geo-blocked")

        monkeypatch.setattr(api, "fetch_klines", down)
        api._candles.clear()
        api.engine.charts = {"ETH": {"candles": [{"time": 1, "open": 1, "high": 1, "low": 1, "close": 1}]}}
        assert c.get("/api/candles/ETH?interval=4h").json()["source"] == "engine"
        assert c.get("/api/candles/ETH?interval=1m").status_code == 503
        api.engine.charts = {}


def test_fresh_start_is_super_admin_only_and_needs_confirmation(monkeypatch):
    ran = []
    monkeypatch.setattr(api.engine, "fresh_start", lambda by: {"by": by, "closed_positions": 3, "cancelled_orders": 1,
                                                               "cleared_signals": 9, "paper_start": 1})
    monkeypatch.setattr(api, "run_cycle", lambda: ran.append(1) or [])
    api.auth.create_user("member", "membersecret1", "user")
    with TestClient(api.app) as c:
        _login(c, "member", "membersecret1")
        assert c.post("/api/admin/fresh-start", json={"confirm": "FRESH START"}).status_code == 403
    with TestClient(api.app) as c:
        _login(c)
        assert c.post("/api/admin/fresh-start", json={"confirm": "yes"}).status_code == 400
        r = c.post("/api/admin/fresh-start", json={"confirm": "fresh start"}).json()
        assert r["closed_positions"] == 3 and r["new_orders"] == 0 and ran == [1]


def test_pages_always_revalidate_so_deploys_show_at_once():
    with TestClient(api.app) as c:
        assert c.get("/login/").headers["cache-control"] == "no-cache"
        assert c.get("/api/health").headers["cache-control"] == "no-store"


def test_app_crash_reports_reach_the_super_admin_only():
    with TestClient(api.app) as c:
        r = c.post("/api/client-error", json={"message": "TypeError: boom", "where": "Main", "platform": "android", "version": "1.0.0"})
        assert r.json()["ok"]
        _login(c)
        msgs = [e["message"] for e in c.get("/api/admin/activity").json()]
        assert any("TypeError: boom" in m and "android" in m for m in msgs)
        assert not any("boom" in e["message"] for e in c.get("/api/activity?limit=2000").json())


def test_relayed_trades_reach_only_subscribed_screens():
    with TestClient(api.app) as c:
        _login(c)
        with c.websocket_connect("/ws?trades=1") as sub, c.websocket_connect("/ws") as plain:
            assert sub.receive_json()["type"] == "hello" and plain.receive_json()["type"] == "hello"
            api.relay.add({"e": "aggTrade", "s": "BTCUSDT", "p": "60000.5", "q": "0.01", "T": 1, "E": 2, "a": 77})
            api.hub.loop.call_soon_threadsafe(lambda: api.hub.publish_trades(api.relay.flush()))
            m = sub.receive_json()
            assert m == {"type": "trades", "t": [["BTCUSDT", 60000.5, 0.01, 1, 2, 77]]}
            plain.send_text("ping")
            assert plain.receive_json()["type"] == "pong"            # no trades on the plain socket
        assert c.get("/api/health").json()["relay"]["trades"] >= 1


def test_model_sizing_setting_and_lab_are_super_admin_only():
    api.auth.create_user("member2", "membersecret2", "user")
    with TestClient(api.app) as c:
        _login(c, "member2", "membersecret2")
        assert c.put("/api/settings", json={"sizing": "live"}).status_code == 403
        assert c.get("/api/admin/lab").status_code == 403
    with TestClient(api.app) as c:
        _login(c)
        assert c.put("/api/settings", json={"sizing": "bogus"}).status_code == 400
        assert c.get("/api/admin/lab").status_code == 200
        if api.engine.sizer.available:
            api.run_cycle = lambda: []                                # no market data in tests
            assert c.put("/api/settings", json={"sizing": "shadow"}).json()["sizing"] == "shadow"


def test_admin_sees_each_users_phone_alert_link():
    with TestClient(api.app) as c:
        _login(c)
        assert c.get("/api/admin/users").json()[0]["phone_connected"] is False
        with c.websocket_connect("/ws?mode=signals") as phone:
            phone.receive_json()
            phone.send_text("ping")
            assert phone.receive_json()["type"] == "pong"
            boss = next(u for u in c.get("/api/admin/users").json() if u["username"] == "boss")
            assert boss["phone_connected"] is True and boss["phone_seen"] > 0
        boss = next(u for u in c.get("/api/admin/users").json() if u["username"] == "boss")
        assert boss["phone_connected"] is False and boss["phone_seen"] > 0


def test_phone_confirms_signals_and_admin_sees_delivery():
    with TestClient(api.app) as c:
        _login(c)
        with c.websocket_connect("/ws?mode=signals") as phone:
            phone.receive_json()
            phone.send_text("ack:41")
            phone.send_text("ack:40")                                  # older acks never move it back
            phone.send_text("ping")
            assert phone.receive_json()["type"] == "pong"
            boss = next(u for u in c.get("/api/admin/users").json() if u["username"] == "boss")
            assert boss["phone_ack"]["id"] == 41
        api.check_delivery(42)                                         # newer signal not confirmed -> warning
        assert any("not confirmed by boss" in e["message"] for e in c.get("/api/admin/activity").json())
        h = c.get("/api/admin/health").json()
        assert {i["name"] for i in h["items"]} >= {"Market data", "Engine cycle", "Phone alerts", "Signal delivery"}
