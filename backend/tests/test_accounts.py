from datetime import timedelta

import httpx
import pytest
from sqlalchemy import update

from app import db
from app.config import get_settings
from app.models import Invitation, utcnow

from .test_api import client, login, solve  # noqa: F401 - fixture

H = {"X-Requested-With": "SignalDesk"}


async def join(c, token, username="rahul", password="a long password 1"):
    cap = (await c.get("/api/auth/captcha")).json()
    return await c.post("/api/auth/join", json={
        "token": token, "username": username, "password": password,
        "captcha_token": cap["token"], "captcha_answer": str(solve(cap["question"]))})


def fresh(c: httpx.AsyncClient) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=c._transport, base_url=str(c.base_url))


async def test_invite_only_members(client, monkeypatch):  # noqa: F811
    monkeypatch.setenv("SITE_PRIVATE", "true")
    get_settings.cache_clear()
    # members cannot be created without the super admin
    assert (await client.get("/api/admin/invitations")).status_code == 401
    assert (await login(client)).status_code == 204                     # super admin
    me = (await client.get("/api/auth/me")).json()
    assert me == {"username": "admin", "role": "admin"}
    inv = (await client.post("/api/admin/invitations", json={"note": "Rahul"}, headers=H)).json()
    assert inv["state"] == "open" and "/join/" in inv["url"]
    token = inv["url"].rsplit("/", 1)[1]
    other = (await client.post("/api/admin/invitations", json={"note": "Priya"}, headers=H)).json()

    async with fresh(client) as guest:
        assert (await guest.get("/api/meta")).status_code == 401           # private site
        assert (await guest.get(f"/api/auth/invite/{token}")).json()["valid"] is True
        assert (await guest.get("/api/auth/invite/nope")).json()["valid"] is False
        assert (await join(guest, token, password="short")).status_code == 422
        assert (await join(guest, token, username="admin")).status_code == 422
        r = await join(guest, token)
        assert r.status_code == 201 and r.json() == {"username": "rahul"}
        assert (await guest.get("/api/meta")).status_code == 200           # signed in as a member
        assert (await guest.get("/api/auth/me")).json() == {"username": "rahul", "role": "member"}
        assert (await guest.get("/api/admin/overview")).status_code == 403  # not the admin console

    async with fresh(client) as second:                                   # the same link again
        assert (await second.get(f"/api/auth/invite/{token}")).json()["valid"] is False
        assert (await join(second, token, username="someone")).status_code == 410
        assert (await join(second, other["url"].rsplit("/", 1)[1], username="rahul")).status_code == 409
        assert (await login(second, username="Rahul", password="a long password 1")).status_code == 204
        assert (await second.get("/api/meta")).status_code == 200

    rows = {i["note"]: i for i in (await client.get("/api/admin/invitations")).json()}
    assert rows["Rahul"]["state"] == "used" and rows["Priya"]["state"] == "open"

    # revoked and expired links stop working
    assert (await client.delete(f"/api/admin/invitations/{other['id']}", headers=H)).status_code == 204
    async with fresh(client) as g:
        assert (await join(g, other["url"].rsplit("/", 1)[1], username="priya")).status_code == 410
    late = (await client.post("/api/admin/invitations", json={"note": "Late"}, headers=H)).json()
    async with db.sessions()() as s:
        await s.execute(update(Invitation).where(Invitation.id == late["id"])
                        .values(expires_at=utcnow() - timedelta(minutes=1)))
        await s.commit()
    async with fresh(client) as g:
        assert (await join(g, late["url"].rsplit("/", 1)[1], username="late")).status_code == 410

    # a disabled member is signed out at once and cannot sign in again
    users = (await client.get("/api/admin/users")).json()
    rahul = next(u for u in users if u["username"] == "rahul")
    async with fresh(client) as m:
        assert (await login(m, username="rahul", password="a long password 1")).status_code == 204
        off = await client.put(f"/api/admin/users/{rahul['id']}", json={"active": False}, headers=H)
        assert off.json()["active"] is False
        assert (await m.get("/api/meta")).status_code == 401
        assert (await login(m, username="rahul", password="a long password 1")).status_code == 401


@pytest.mark.parametrize("password", ["a long password 1"])
def test_password_hash(password):
    from app.api import auth
    h = auth.hash_password(password)
    assert h.startswith("scrypt$") and password not in h
    assert auth.check_password(password, h) and not auth.check_password("wrong one", h)
    assert auth.hash_password(password) != h  # salted
