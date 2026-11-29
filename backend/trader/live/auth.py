"""Private access: super admin + invited users, local captcha, login rate limiting, 7-day sessions.

- Passwords: PBKDF2-HMAC-SHA256, 310k iterations, per-user salt (standard library only).
- Sessions: random 256-bit tokens; only their SHA-256 is stored. Valid 7 days, renewed on use (sliding).
  Web uses an HttpOnly cookie; the mobile app sends the same token as `Authorization: Bearer`.
- Invites: one-time codes created by the super admin, valid 7 days by default.
- Captcha: self-hosted SVG text captcha (no third-party service), one-time, 5 minutes.
- Rate limit: 5 failed logins per username or IP within 15 minutes locks that key for 15 minutes.
"""
from __future__ import annotations

import hashlib
import hmac
import math
import random
import re
import secrets
import threading
import time

from trader.live.store import Store

SESSION_DAYS = 7
SESSION_SECONDS = SESSION_DAYS * 86400
COOKIE = "koroux_session"
ITERATIONS = 310_000
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
CAPTCHA_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY COLLATE NOCASE, pw_hash TEXT NOT NULL, role TEXT NOT NULL,
    created INTEGER NOT NULL, invited_by TEXT, active INTEGER NOT NULL DEFAULT 1, equity REAL NOT NULL DEFAULT 10000);
CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, username TEXT NOT NULL, created INTEGER NOT NULL,
    expires INTEGER NOT NULL, agent TEXT);
CREATE TABLE IF NOT EXISTS invites (code_hash TEXT PRIMARY KEY, created_by TEXT NOT NULL, created INTEGER NOT NULL,
    expires INTEGER NOT NULL, used_by TEXT, note TEXT);
"""


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, it, salt, dk = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(calc.hex(), dk)
    except Exception:
        return False


class AuthError(Exception):
    pass


class Auth:
    def __init__(self, store: Store):
        self.store = store
        self.db = store.db
        self._lock = threading.Lock()
        self.db.executescript(SCHEMA)
        self._dummy = hash_password("timing-equaliser")

    # ---------------------------------------------------------------------------------- users
    def create_user(self, username: str, password: str, role: str = "user", invited_by: str | None = None) -> dict:
        if not USERNAME_RE.match(username or ""):
            raise AuthError("User ID must be 3-32 letters, numbers, dot, dash or underscore.")
        if len(password or "") < 8:
            raise AuthError("Password must be at least 8 characters.")
        if role not in ("super_admin", "user"):
            raise AuthError("Unknown role.")
        with self._lock:
            if self.db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
                raise AuthError("That user ID is taken.")
            self.db.execute("INSERT INTO users (username, pw_hash, role, created, invited_by) VALUES (?,?,?,?,?)",
                            (username, hash_password(password), role, int(time.time()), invited_by))
            self.db.commit()
        return self.user(username)

    def user(self, username: str) -> dict | None:
        r = self.db.execute("SELECT username, role, created, invited_by, active, equity FROM users WHERE username = ?",
                            (username,)).fetchone()
        return dict(r) if r else None

    def users(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT username, role, created, invited_by, active, equity FROM users ORDER BY created")]

    def has_super_admin(self) -> bool:
        return bool(self.db.execute("SELECT 1 FROM users WHERE role = 'super_admin' AND active = 1").fetchone())

    def set_active(self, username: str, active: bool) -> None:
        with self._lock:
            self.db.execute("UPDATE users SET active = ? WHERE username = ? AND role != 'super_admin'", (int(active), username))
            if not active:
                self.db.execute("DELETE FROM sessions WHERE username = ?", (username,))
            self.db.commit()

    def set_password(self, username: str, password: str) -> None:
        if len(password or "") < 8:
            raise AuthError("Password must be at least 8 characters.")
        with self._lock:
            self.db.execute("UPDATE users SET pw_hash = ? WHERE username = ?", (hash_password(password), username))
            self.db.execute("DELETE FROM sessions WHERE username = ?", (username,))
            self.db.commit()

    def set_equity(self, username: str, equity: float) -> None:
        with self._lock:
            self.db.execute("UPDATE users SET equity = ? WHERE username = ?", (float(equity), username))
            self.db.commit()

    def authenticate(self, username: str, password: str) -> dict | None:
        r = self.db.execute("SELECT username, pw_hash, active FROM users WHERE username = ?", (username or "",)).fetchone()
        if not r:
            verify_password(password or "", self._dummy)              # same work either way: no user enumeration
            return None
        if not r["active"] or not verify_password(password or "", r["pw_hash"]):
            return None
        return self.user(r["username"])

    # ---------------------------------------------------------------------------------- sessions
    def create_session(self, username: str, agent: str = "") -> str:
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        with self._lock:
            self.db.execute("INSERT INTO sessions VALUES (?,?,?,?,?)", (_sha(token), username, now, now + SESSION_SECONDS, agent[:200]))
            self.db.execute("DELETE FROM sessions WHERE expires < ?", (now,))
            self.db.commit()
        return token

    def session_user(self, token: str | None) -> tuple[dict | None, bool]:
        """(user, renewed). Sessions slide: any use more than a day after issue extends them to 7 days."""
        if not token:
            return None, False
        now = int(time.time())
        r = self.db.execute("SELECT username, expires FROM sessions WHERE token_hash = ?", (_sha(token),)).fetchone()
        if not r or r["expires"] < now:
            return None, False
        u = self.user(r["username"])
        if not u or not u["active"]:
            return None, False
        renewed = False
        if r["expires"] - now < SESSION_SECONDS - 86400:
            with self._lock:
                self.db.execute("UPDATE sessions SET expires = ? WHERE token_hash = ?", (now + SESSION_SECONDS, _sha(token)))
                self.db.commit()
            renewed = True
        return u, renewed

    def revoke(self, token: str) -> None:
        with self._lock:
            self.db.execute("DELETE FROM sessions WHERE token_hash = ?", (_sha(token),))
            self.db.commit()

    # ---------------------------------------------------------------------------------- invites
    def create_invite(self, created_by: str, days: int = 7, note: str = "") -> dict:
        code = "KX-" + "-".join("".join(secrets.choice(CAPTCHA_ALPHABET) for _ in range(4)) for _ in range(3))
        now = int(time.time())
        with self._lock:
            self.db.execute("INSERT INTO invites VALUES (?,?,?,?,?,?)", (_sha(code), created_by, now, now + days * 86400, None, note[:120]))
            self.db.commit()
        return {"code": code, "expires": now + days * 86400, "note": note}

    def invites(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT substr(code_hash, 1, 8) AS id, created_by, created, expires, used_by, note FROM invites ORDER BY created DESC")]

    def redeem_invite(self, code: str, username: str, password: str) -> dict:
        now = int(time.time())
        r = self.db.execute("SELECT created_by, expires, used_by FROM invites WHERE code_hash = ?", (_sha((code or "").strip().upper()),)).fetchone()
        if not r or r["used_by"] or r["expires"] < now:
            raise AuthError("This invite code is invalid, used or expired.")
        u = self.create_user(username, password, "user", invited_by=r["created_by"])
        with self._lock:
            self.db.execute("UPDATE invites SET used_by = ? WHERE code_hash = ?", (username, _sha(code.strip().upper())))
            self.db.commit()
        return u


class Captcha:
    """Self-hosted text captcha rendered as SVG: distorted characters, noise curves and dots."""

    def __init__(self, ttl: int = 300):
        self.ttl = ttl
        self._items: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()

    def new(self) -> dict:
        rnd = random.SystemRandom()
        answer = "".join(rnd.choice(CAPTCHA_ALPHABET) for _ in range(5))
        cid = secrets.token_urlsafe(16)
        now = time.time()
        with self._lock:
            self._items = {k: v for k, v in self._items.items() if v[1] > now}
            self._items[cid] = (answer, now + self.ttl)
        return {"id": cid, "svg": self._svg(answer, rnd), "expires_in": self.ttl}

    def verify(self, cid: str, guess: str) -> bool:
        with self._lock:
            item = self._items.pop(cid or "", None)               # one attempt per captcha
        return bool(item) and item[1] > time.time() and hmac.compare_digest(item[0], (guess or "").strip().upper())

    @staticmethod
    def _svg(text: str, rnd: random.Random, w: int = 200, h: int = 64) -> str:
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                 f'<rect width="{w}" height="{h}" rx="14" fill="#F3F4F0"/>']
        for _ in range(5):
            x1, y1, x2, y2 = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(0, w), rnd.uniform(0, h)
            cx, cy = rnd.uniform(0, w), rnd.uniform(-h, 2 * h)
            parts.append(f'<path d="M{x1:.0f},{y1:.0f} Q{cx:.0f},{cy:.0f} {x2:.0f},{y2:.0f}" stroke="#{rnd.choice(["9FC72A", "494B57", "2350BE", "C0193F"])}" '
                         f'stroke-width="{rnd.uniform(1, 2.2):.1f}" fill="none" opacity="0.55"/>')
        for i, ch in enumerate(text):
            x = 22 + i * 36 + rnd.uniform(-4, 4)
            y = 44 + rnd.uniform(-7, 7)
            rot = rnd.uniform(-28, 28)
            size = rnd.uniform(28, 36)
            skew = rnd.uniform(-12, 12)
            parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="Georgia, serif" font-size="{size:.0f}" font-weight="700" '
                         f'fill="#{rnd.choice(["121319", "0A7A45", "2350BE", "494B57"])}" '
                         f'transform="rotate({rot:.0f} {x:.0f} {y:.0f}) skewX({skew:.0f})">{ch}</text>')
        for _ in range(40):
            parts.append(f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h):.0f}" r="{rnd.uniform(0.6, 1.6):.1f}" fill="#494B57" opacity="0.5"/>')
        parts.append(f'<path d="M0,{rnd.uniform(20, 44):.0f} ' + " ".join(
            f'L{x},{h / 2 + 14 * math.sin(x / 23 + rnd.uniform(0, .3)):.0f}' for x in range(0, w + 1, 10)) +
            '" stroke="#121319" stroke-width="1.4" fill="none" opacity="0.35"/>')
        parts.append("</svg>")
        return "".join(parts)


class RateLimiter:
    def __init__(self, max_failures: int = 5, window: int = 900, lockout: int = 900):
        self.max, self.window, self.lockout = max_failures, window, lockout
        self._fails: dict[str, list[float]] = {}
        self._locked: dict[str, float] = {}
        self._lock = threading.Lock()

    def locked(self, *keys: str) -> int:
        now = time.time()
        return max([int(self._locked.get(k, 0) - now) for k in keys] + [0])

    def fail(self, *keys: str) -> None:
        now = time.time()
        with self._lock:
            for k in keys:
                f = [t for t in self._fails.get(k, []) if t > now - self.window] + [now]
                self._fails[k] = f
                if len(f) >= self.max:
                    self._locked[k] = now + self.lockout
                    self._fails[k] = []

    def success(self, *keys: str) -> None:
        with self._lock:
            for k in keys:
                self._fails.pop(k, None)
                self._locked.pop(k, None)
