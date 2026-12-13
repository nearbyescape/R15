"""Accounts: sign-in for everyone, invite-only member sign-up, and member management for the super admin.

The super admin (ADMIN_USERNAME / ADMIN_PASSWORD) creates invitation links; each link is for one person,
expires after INVITE_DAYS and stops working the moment an account is created with it (the database
marks it used in the same statement that checks it, so two people cannot use one link). Members can
see the dashboard; only the super admin can open the admin console.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import re
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Settings, get_settings
from ..db import get_session
from ..models import Invitation, User, utcnow
from ..services import repo
from . import auth

router = APIRouter(prefix="/api/auth")
admin_router = APIRouter(prefix="/api/admin")
USERNAME = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,31}$")
MIN_PASSWORD = 10


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Login(BaseModel):
    username: str = Field(max_length=128)
    password: str = Field(max_length=256)
    captcha_token: str = Field(max_length=1024)
    captcha_answer: str = Field(max_length=16)


class Join(Login):
    token: str = Field(max_length=128)


async def _guard(s: AsyncSession, settings: Settings, request: Request, body: Login, kind: str) -> str:
    """Rate limit and security question shared by sign-in and sign-up."""
    ip = auth.client_ip(request)
    auth.check_rate(ip)
    try:
        auth.check_captcha(settings, body.captcha_token, body.captcha_answer)
    except HTTPException:
        auth.record_failure(ip)
        await repo.log_event(s, "warning", f"{kind}.captcha_failed", f"wrong or reused security answer from {ip}")
        await s.commit()
        raise
    return ip


@router.get("/captcha")
async def captcha(response: Response, settings: Settings = Depends(get_settings)):
    response.headers["Cache-Control"] = "no-store"
    return auth.new_captcha(settings)


@router.post("/login", status_code=204)
async def login(body: Login, request: Request, response: Response, settings: Settings = Depends(get_settings),
                s: AsyncSession = Depends(get_session)):
    ip = await _guard(s, settings, request, body, "login")
    name = body.username.strip()
    if settings.admin_password and auth.verify_password(settings, name, body.password):
        auth.issue(response, settings, name, "admin")
        await repo.log_event(s, "info", "admin.login", f"super admin signed in from {ip}")
        await s.commit()
        return
    user = await s.scalar(select(User).where(User.username == name.lower()))
    stored = user.password_hash if user is not None else auth._DUMMY_HASH
    ok = await asyncio.to_thread(auth.check_password, body.password, stored)  # scrypt off the event loop
    if user is None or not user.active or not ok:
        auth.record_failure(ip)
        await repo.log_event(s, "warning", "login.failed", f"failed sign-in for {name[:32]!r} from {ip}")
        await s.commit()
        raise HTTPException(401, "invalid credentials")
    user.last_login_at = utcnow()
    auth.issue(response, settings, user.username, "member", user.id)
    await repo.log_event(s, "info", "member.login", f"{user.username} signed in from {ip}")
    await s.commit()


@router.post("/logout", status_code=204)
async def logout(response: Response, settings: Settings = Depends(get_settings)):
    auth.clear(response, settings)


@router.get("/me")
async def me(p: auth.Principal = Depends(auth.require_user)):
    return {"username": p.username, "role": p.role}


async def _open_invite(s: AsyncSession, token: str) -> Invitation | None:
    inv = await s.scalar(select(Invitation).where(Invitation.token_hash == token_hash(token)))
    if inv is None or inv.used_at or inv.revoked_at or inv.expires_at <= utcnow():
        return None
    return inv


@router.get("/invite/{token}")
async def invite(token: str, s: AsyncSession = Depends(get_session)):
    """Whether a join link still works (it says nothing else about the invitation)."""
    inv = await _open_invite(s, token)
    return {"valid": inv is not None, "expires_at": inv.expires_at if inv else None}


@router.post("/join", status_code=201)
async def join(body: Join, request: Request, response: Response, settings: Settings = Depends(get_settings),
               s: AsyncSession = Depends(get_session)):
    ip = await _guard(s, settings, request, body, "join")
    name = body.username.strip().lower()
    if not USERNAME.match(name) or hmac.compare_digest(name, settings.admin_username.lower()):
        raise HTTPException(422, "username: 3-32 characters, letters, digits, dot, dash or underscore")
    if len(body.password) < MIN_PASSWORD:
        raise HTTPException(422, f"password: at least {MIN_PASSWORD} characters")
    if await s.scalar(select(User.id).where(User.username == name)):
        raise HTTPException(409, "that username is taken")
    now = utcnow()
    claimed = await s.execute(update(Invitation).where(
        Invitation.token_hash == token_hash(body.token), Invitation.used_at.is_(None),
        Invitation.revoked_at.is_(None), Invitation.expires_at > now).values(used_at=now))
    if claimed.rowcount != 1:  # unknown, used, revoked or expired; checked and used in one statement
        auth.record_failure(ip)
        await s.rollback()
        raise HTTPException(410, "this invitation link is no longer valid")
    inv = await s.scalar(select(Invitation).where(Invitation.token_hash == token_hash(body.token)))
    hashed = await asyncio.to_thread(auth.hash_password, body.password)  # scrypt off the event loop
    user = User(username=name, password_hash=hashed, role="member", active=True,
                invitation_id=inv.id, last_login_at=now)
    s.add(user)
    try:
        await s.flush()
    except IntegrityError:  # the same name taken by a simultaneous join: the invitation stays unused
        await s.rollback()
        raise HTTPException(409, "that username is taken") from None
    inv.used_by = user.id
    await repo.log_event(s, "info", "member.joined", f"{name} joined with invitation {inv.id} ({inv.note})")
    await s.commit()
    auth.issue(response, settings, user.username, "member", user.id)
    return {"username": user.username}


# ------------------------------------------------------------------ super admin: members & invitations
class NewInvitation(BaseModel):
    note: str = Field(default="", max_length=120)


def _invitation_out(i: Invitation, now) -> dict:
    state = ("used" if i.used_at else "revoked" if i.revoked_at else "expired" if i.expires_at <= now else "open")
    return {"id": i.id, "note": i.note, "created_at": i.created_at, "expires_at": i.expires_at, "used_at": i.used_at,
            "used_by": i.used_by, "revoked_at": i.revoked_at, "state": state}


@admin_router.get("/invitations")
async def invitations(user: str = Depends(auth.require_admin), s: AsyncSession = Depends(get_session)):
    rows = (await s.scalars(select(Invitation).order_by(Invitation.id.desc()).limit(200))).all()
    now = utcnow()
    return [_invitation_out(i, now) for i in rows]


@admin_router.post("/invitations", status_code=201)
async def create_invitation(body: NewInvitation, user: str = Depends(auth.require_admin),
                            s: AsyncSession = Depends(get_session), settings: Settings = Depends(get_settings)):
    """The link is shown once: only its hash is stored."""
    token = secrets.token_urlsafe(24)
    inv = Invitation(token_hash=token_hash(token), note=body.note.strip(), created_by=user,
                     expires_at=utcnow() + timedelta(days=settings.invite_days))
    s.add(inv)
    await s.flush()
    await repo.log_event(s, "info", "invite.created", f"invitation {inv.id} for {inv.note or 'unnamed'} by {user}")
    await s.commit()
    return {**_invitation_out(inv, utcnow()), "url": f"{settings.public_base_url.rstrip('/')}/join/{token}"}


@admin_router.delete("/invitations/{inv_id}", status_code=204)
async def revoke_invitation(inv_id: int, user: str = Depends(auth.require_admin),
                            s: AsyncSession = Depends(get_session)):
    inv = await s.get(Invitation, inv_id)
    if inv is None:
        raise HTTPException(404, "no such invitation")
    if not inv.used_at and not inv.revoked_at:
        inv.revoked_at = utcnow()
        await repo.log_event(s, "info", "invite.revoked", f"invitation {inv.id} revoked by {user}")
        await s.commit()


@admin_router.get("/users")
async def users(user: str = Depends(auth.require_admin), s: AsyncSession = Depends(get_session)):
    rows = (await s.scalars(select(User).order_by(User.id))).all()
    return [{"id": u.id, "username": u.username, "role": u.role, "active": u.active, "created_at": u.created_at,
             "last_login_at": u.last_login_at} for u in rows]


class UserUpdate(BaseModel):
    active: bool


@admin_router.put("/users/{user_id}")
async def update_user(user_id: int, body: UserUpdate, user: str = Depends(auth.require_admin),
                      s: AsyncSession = Depends(get_session)):
    u = await s.get(User, user_id)
    if u is None:
        raise HTTPException(404, "no such member")
    u.active = body.active
    await repo.log_event(s, "info", "member.updated",
                         f"{u.username} {'enabled' if body.active else 'disabled'} by {user}")
    await s.commit()
    return {"id": u.id, "username": u.username, "active": u.active}


async def member_count(s: AsyncSession) -> int:
    return int(await s.scalar(select(func.count()).select_from(User).where(User.active.is_(True))) or 0)
