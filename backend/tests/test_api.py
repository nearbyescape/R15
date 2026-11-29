import os
import tempfile

os.environ["TP_SCHEDULER"] = "0"
os.environ["TP_DB"] = tempfile.mktemp(suffix=".db")

from fastapi.testclient import TestClient  # noqa: E402

from trader.live import api  # noqa: E402


def test_health_meta_settings_and_tokens():
    with TestClient(api.app) as c:
        assert c.get("/api/health").json()["ok"]
        assert [a["asset"] for a in c.get("/api/meta").json()["assets"]] == ["BTC", "ETH", "GOLD", "SILVER"]
        assert c.put("/api/settings", json={"risk_level": "nope"}).status_code == 400
        assert c.post("/api/push/register", json={"token": "ExponentPushToken[x]", "platform": "ios"}).json()["ok"]
        assert api.store.tokens() == ["ExponentPushToken[x]"]
        assert c.request("DELETE", "/api/push/register", json={"token": "ExponentPushToken[x]"}).json()["ok"]
        assert api.store.tokens() == []
        assert c.get("/api/chart/DOGE").status_code == 404


def test_websocket_sends_hello_and_activity():
    with TestClient(api.app) as c:
        with c.websocket_connect("/ws") as ws:
            hello = ws.receive_json()
            assert hello["type"] == "hello"
            api.log.emit("test", "hello from test")
            msg = ws.receive_json()
            assert msg["type"] == "activity" and msg["event"]["message"] == "hello from test"
            assert isinstance(msg["event"]["ts"], int)
