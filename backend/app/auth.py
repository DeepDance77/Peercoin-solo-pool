"""Administratorzugang (Phase 11b). Nur Standardbibliothek.

- Passwort-Hash mit scrypt (Salz je Passwort, Parameter werden mitgespeichert), konstante Vergleichszeit.
- Erstes Einrichten nur mit einem EINMALIGEN Einrichtungscode aus einer Datei im Datenvolumen (0600).
  Sonst koennte jeder im Netz, der das Dashboard zuerst aufruft, das Passwort setzen.
- Sitzungs-Tokens: 256 Bit zufaellig, in der Datenbank nur als SHA-256-Hash, mit Ablaufzeit.
- Schutz gegen Raten: nach 5 Fehlversuchen je IP in 15 Minuten gesperrt.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from collections import OrderedDict
from typing import Callable

from .db import Database

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1
MIN_PASSWORD_LENGTH = 10
SESSION_SECONDS = 12 * 3600
MAX_FAILURES, FAILURE_WINDOW, LOCKOUT = 5, 900.0, 900.0


class AuthError(Exception):
    def __init__(self, message: str, code: str = "auth"):
        super().__init__(message)
        self.code = code


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=128 * 1024 * 1024, dklen=32)


def check_password_policy(password: object) -> str:
    if not isinstance(password, str):
        raise AuthError("password must be text", "weak_password")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AuthError(f"password must be at least {MIN_PASSWORD_LENGTH} characters", "weak_password")
    if len(password) > 256:
        raise AuthError("password too long", "weak_password")
    if len(set(password)) < 4:
        raise AuthError("password is too repetitive", "weak_password")
    return password


class AuthStore:
    def __init__(self, db: Database, *, setup_code_path: str | None = None, clock: Callable[[], float] = time.time):
        self.db, self.setup_code_path, self._clock = db, setup_code_path, clock
        self._failures: OrderedDict[str, list[float]] = OrderedDict()
        self._locked_until: dict[str, float] = {}

    # -- Einrichtung --------------------------------------------------------
    def has_admin(self) -> bool:
        return self.db.query_one("SELECT 1 AS x FROM admin WHERE id=1") is not None

    def ensure_setup_code(self) -> str | None:
        """Legt den Einrichtungscode an (nur solange kein Admin existiert) und liefert ihn zurueck."""
        if self.has_admin() or not self.setup_code_path:
            return None
        if os.path.exists(self.setup_code_path):
            with open(self.setup_code_path, encoding="utf-8") as fh:
                code = fh.read().strip()
            if code:
                return code
        code = secrets.token_hex(8)
        os.makedirs(os.path.dirname(os.path.abspath(self.setup_code_path)), exist_ok=True)
        fd = os.open(self.setup_code_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(code + "\n")
        os.chmod(self.setup_code_path, 0o600)
        return code

    def setup(self, password: str, setup_code: str, ip: str = "?") -> None:
        if self.has_admin():
            raise AuthError("an administrator already exists", "already_setup")
        self._check_locked(ip)
        expected = self.ensure_setup_code()
        if expected is None or not isinstance(setup_code, str) or not hmac.compare_digest(
                setup_code.strip().encode(), expected.encode()):
            self._record_failure(ip)
            raise AuthError("invalid setup code", "bad_setup_code")
        check_password_policy(password)
        salt = secrets.token_bytes(16)
        now = self._clock()
        self.db.execute("INSERT INTO admin(id,salt,hash,n,r,p,created_at,updated_at) VALUES (1,?,?,?,?,?,?,?)",
                        (salt, _scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P), SCRYPT_N, SCRYPT_R, SCRYPT_P, now, now))
        if self.setup_code_path and os.path.exists(self.setup_code_path):
            os.remove(self.setup_code_path)          # Code ist verbraucht
        self._clear_failures(ip)

    # -- Anmeldung -------------------------------------------------------------
    def _check_locked(self, ip: str) -> None:
        until = self._locked_until.get(ip)
        if until and self._clock() < until:
            raise AuthError(f"too many failed attempts, try again in {int(until - self._clock()) + 1} s", "locked")
        if until:
            del self._locked_until[ip]

    def _record_failure(self, ip: str) -> None:
        now = self._clock()
        hist = [t for t in self._failures.get(ip, []) if now - t < FAILURE_WINDOW] + [now]
        self._failures[ip] = hist
        self._failures.move_to_end(ip)
        while len(self._failures) > 1000:
            self._failures.popitem(last=False)
        if len(hist) >= MAX_FAILURES:
            self._locked_until[ip] = now + LOCKOUT
            self._failures.pop(ip, None)

    def _clear_failures(self, ip: str) -> None:
        self._failures.pop(ip, None)
        self._locked_until.pop(ip, None)

    def _verify_password(self, password: object) -> bool:
        row = self.db.query_one("SELECT salt, hash, n, r, p FROM admin WHERE id=1")
        if row is None or not isinstance(password, str) or len(password) > 256:
            _scrypt("x", b"\0" * 16, SCRYPT_N, SCRYPT_R, SCRYPT_P)     # gleiche Rechenzeit, kein Zeitkanal
            return False
        return hmac.compare_digest(_scrypt(password, row["salt"], row["n"], row["r"], row["p"]), row["hash"])

    def login(self, password: str, ip: str = "?") -> str:
        self._check_locked(ip)
        if not self._verify_password(password):
            self._record_failure(ip)
            raise AuthError("invalid password", "bad_password")
        self._clear_failures(ip)
        token = secrets.token_urlsafe(32)
        now = self._clock()
        self.db.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
        self.db.execute("INSERT INTO sessions(token_hash,created_at,expires_at,ip) VALUES (?,?,?,?)",
                        (hashlib.sha256(token.encode()).hexdigest(), now, now + SESSION_SECONDS, ip))
        return token

    def verify(self, token: object) -> bool:
        if not isinstance(token, str) or not token or len(token) > 200:
            return False
        row = self.db.query_one("SELECT expires_at FROM sessions WHERE token_hash=?",
                                (hashlib.sha256(token.encode()).hexdigest(),))
        return row is not None and row["expires_at"] > self._clock()

    def logout(self, token: str) -> None:
        if isinstance(token, str):
            self.db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))

    def change_password(self, old: str, new: str, ip: str = "?") -> None:
        self._check_locked(ip)
        if not self._verify_password(old):
            self._record_failure(ip)
            raise AuthError("invalid password", "bad_password")
        check_password_policy(new)
        salt = secrets.token_bytes(16)
        with self.db.transaction() as c:
            c.execute("UPDATE admin SET salt=?, hash=?, n=?, r=?, p=?, updated_at=? WHERE id=1",
                      (salt, _scrypt(new, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P), SCRYPT_N, SCRYPT_R, SCRYPT_P, self._clock()))
            c.execute("DELETE FROM sessions")                         # alle Sitzungen ungueltig machen
