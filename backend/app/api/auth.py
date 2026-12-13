"""Sessions: a signed JWT in an httpOnly SameSite=Strict cookie, scope "admin" for the super admin
(ADMIN_USERNAME / ADMIN_PASSWORD) or "member" for an invited member account (app/api/accounts.py).

Mutating admin requests must also carry `X-Requested-With: SignalDesk` (CSRF defence in depth).
The login form also answers a small arithmetic question (self-hosted captcha, no third party).
Failed logins and wrong answers are rate limited per client IP.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, Request, Response, status
from .. import db
from ..config import Settings, get_settings
from ..models import User

COOKIE = "sd_session"
CSRF_HEADER = "x-requested-with"
CSRF_VALUE = "SignalDesk"
_failures: dict[str, deque] = defaultdict(deque)
MAX_FAILURES, WINDOW_S = 8, 900
CAPTCHA_TTL_S = 300
_used_captchas: dict[str, float] = {}  # id -> expiry: each question is accepted once


def client_ip(request: Request) -> str:
    """nginx resolves the real client address (trusted proxies only) into X-Real-IP; never trust a
    raw, client-supplied X-Forwarded-For here or the login rate limit can be bypassed."""
    real = request.headers.get("x-real-ip")
    if real:
        return real.strip()
    return request.client.host if request.client else "?"


def check_rate(ip: str) -> None:
    q = _failures[ip]
    now = time.monotonic()
    while q and now - q[0] > WINDOW_S:
        q.popleft()
    if len(q) >= MAX_FAILURES:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "too many attempts, try again later")


def record_failure(ip: str) -> None:
    _failures[ip].append(time.monotonic())


def verify_password(settings: Settings, username: str, password: str) -> bool:
    if not settings.admin_password:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "admin is disabled (ADMIN_PASSWORD not set)")
    ok_user = hmac.compare_digest(username.encode(), settings.admin_username.encode())
    ok_pass = hmac.compare_digest(password.encode(), settings.admin_password.get_secret_value().encode())
    return ok_user and ok_pass


def _captcha_mac(settings: Settings, cid: str, answer: int) -> str:
    key = settings.secret_key.get_secret_value().encode()
    return hmac.new(key, f"captcha:{cid}:{answer}".encode(), hashlib.sha256).hexdigest()


def new_captcha(settings: Settings) -> dict:
    """A small sum, product or difference. The token carries a keyed hash of the answer (the 80-odd
    possible answers cannot be tried offline without SECRET_KEY), an id and a 5-minute expiry."""
    op = secrets.choice("+−×")
    if op == "+":
        a, b = 2 + secrets.randbelow(18), 2 + secrets.randbelow(8)
        answer = a + b
    elif op == "−":
        b = 2 + secrets.randbelow(8)
        a = b + 1 + secrets.randbelow(12)
        answer = a - b
    else:
        a, b = 2 + secrets.randbelow(8), 2 + secrets.randbelow(5)
        answer = a * b
    cid, now = secrets.token_urlsafe(12), int(time.time())
    token = jwt.encode({"scope": "captcha", "jti": cid, "h": _captcha_mac(settings, cid, answer),
                        "exp": now + CAPTCHA_TTL_S}, settings.secret_key.get_secret_value(), algorithm="HS256")
    return {"question": f"{a} {op} {b}", "token": token, "expires_in": CAPTCHA_TTL_S}


def check_captcha(settings: Settings, token: str, answer: str) -> None:
    """Raise 400 unless `answer` solves the question in `token`, which is unexpired and unused."""
    try:
        claims = jwt.decode(token, settings.secret_key.get_secret_value(), algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "the security question expired, answer the new one") from None
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid security question") from None
    now = time.time()
    for cid, exp in list(_used_captchas.items()):
        if exp < now:
            del _used_captchas[cid]
    cid = str(claims.get("jti", ""))
    if claims.get("scope") != "captcha" or not cid or cid in _used_captchas:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid security question")
    _used_captchas[cid] = float(claims.get("exp", now + CAPTCHA_TTL_S))
    try:
        value = int(answer.strip().replace("−", "-"))
    except ValueError:
        value = None
    if value is None or not hmac.compare_digest(_captcha_mac(settings, cid, value), str(claims.get("h", ""))):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "wrong answer to the security question")


SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${b64(salt)}${b64(digest)}"


# compared against when the username does not exist, so a wrong name costs the same time as a wrong password
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def check_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        got = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p), dklen=32)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(got, base64.b64decode(digest))


@dataclass(frozen=True)
class Principal:
    username: str
    role: str            # "admin" (the super admin) | "member"
    user_id: int | None = None


def issue(response: Response, settings: Settings, username: str, scope: str = "admin",
          user_id: int | None = None) -> None:
    now = int(time.time())
    claims = {"sub": username, "iat": now, "exp": now + settings.session_hours * 3600, "scope": scope}
    if user_id is not None:
        claims["uid"] = user_id
    token = jwt.encode(claims, settings.secret_key.get_secret_value(), algorithm="HS256")
    response.set_cookie(COOKIE, token, max_age=settings.session_hours * 3600, httponly=True,
                        secure=settings.cookie_secure, samesite="strict", path="/api")


def clear(response: Response, settings: Settings) -> None:
    response.delete_cookie(COOKIE, path="/api", secure=settings.cookie_secure, httponly=True, samesite="strict")


def _claims(request: Request, settings: Settings) -> dict:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not signed in")
    try:
        return jwt.decode(token, settings.secret_key.get_secret_value(), algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session expired") from None


async def require_user(request: Request, settings: Settings = Depends(get_settings)) -> Principal:
    """The super admin or an active member; a member disabled by the admin is signed out at once.
    The member lookup uses its own short session: this guard also protects the live stream, and a
    request-scoped session would hold a database connection for as long as the stream is open."""
    claims = _claims(request, settings)
    if claims.get("scope") == "admin":
        return Principal(claims["sub"], "admin")
    if claims.get("scope") == "member" and claims.get("uid") is not None:
        async with db.sessions()() as s:
            user = await s.get(User, int(claims["uid"]))
            ok = user is not None and user.active
            name, uid = (user.username, user.id) if ok else (None, None)
        if ok:
            return Principal(name, "member", uid)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session expired")


async def require_site_access(request: Request, settings: Settings = Depends(get_settings)) -> Principal | None:
    """The dashboard's data and live stream: open when the site is public, any signed-in account otherwise."""
    if not settings.site_private:
        return None
    return await require_user(request, settings)


def require_admin(request: Request, settings: Settings = Depends(get_settings)) -> str:
    claims = _claims(request, settings)
    if claims.get("scope") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "forbidden")
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get(CSRF_HEADER) != CSRF_VALUE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "missing request header")
    return claims["sub"]
