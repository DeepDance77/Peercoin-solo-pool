"""Routentabelle und Dispatcher (Phase 11d). Unabhaengig vom Web-Framework.

Die FastAPI-Schicht ruft nur `handle_request` auf. Hier liegt alles, was getestet sein muss:
Pfadzuordnung, Anmeldepflicht, JSON-Pruefung, Fehlerabbildung (nie ein Stacktrace nach aussen) und Sicherheits-Header.
Authentifizierung ausschliesslich per `Authorization: Bearer <Token>` (kein Cookie, daher kein CSRF-Risiko)."""
from __future__ import annotations

import inspect
import json
import logging
import math
import re
from dataclasses import dataclass
from typing import Any, Callable

from .service import ApiError, ApiService

log = logging.getLogger("ppcpool.api")
MAX_BODY = 1024 * 1024

SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store", "X-Frame-Options": "DENY",
                    "Referrer-Policy": "no-referrer"}


@dataclass(frozen=True)
class Route:
    method: str
    pattern: str
    handler: str
    auth: bool = True
    args: tuple = ()          # welche Kontextwerte der Handler bekommt: path, query, body, token, ip, host, user

    @property
    def regex(self) -> re.Pattern:
        return re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", self.pattern) + "$")


ROUTES: list[Route] = [
    Route("GET", "/api/health/live", "_live", auth=False),
    Route("GET", "/api/auth/state", "auth_state", auth=False),
    Route("POST", "/api/auth/setup", "setup", auth=False, args=("body", "ip")),
    Route("POST", "/api/auth/login", "login", auth=False, args=("body", "ip")),
    Route("POST", "/api/auth/logout", "logout", args=("token",)),
    Route("POST", "/api/auth/password", "change_password", args=("body", "ip")),
    Route("GET", "/api/overview", "overview"),
    Route("GET", "/api/node", "node"),
    Route("GET", "/api/pool", "pool_info"),
    Route("GET", "/api/miners", "miners"),
    Route("GET", "/api/miners/{worker}", "miner", args=("path:worker",)),
    Route("GET", "/api/attempts", "attempts", args=("query",)),
    Route("GET", "/api/settings", "get_settings"),
    Route("PUT", "/api/settings", "update_settings", args=("body", "user")),
    Route("GET", "/api/payout", "get_payout"),
    Route("PUT", "/api/payout", "set_payout", args=("body", "user")),
    Route("GET", "/api/connection", "connection_info", args=("host",)),
    Route("GET", "/api/blocks", "blocks", args=("query",)),
    Route("GET", "/api/blocks/{hash}", "block", args=("path:hash",)),
    Route("GET", "/api/blocks/{hash}/diagnostics", "block_diagnostics", args=("path:hash", "query")),
    Route("GET", "/api/shares", "shares", args=("query",)),
    Route("GET", "/api/shares/{id}", "share", args=("path:id",)),
    Route("GET", "/api/diagnostics/stats", "diagnostic_stats"),
    Route("GET", "/api/events", "events", args=("query",)),
    Route("GET", "/api/errors", "errors", args=("query",)),
    Route("GET", "/api/difficulty", "difficulty_view"),
    Route("GET", "/api/backups", "list_backups"),
    Route("POST", "/api/backups", "create_backup"),
    Route("POST", "/api/backups/restore", "restore_backup", args=("body",)),
    Route("GET", "/api/config/export", "export_config"),
    Route("POST", "/api/config/import", "import_config", args=("body", "user")),
    Route("GET", "/api/health", "health"),
]
_COMPILED = [(r, r.regex) for r in ROUTES]


def jsonable(obj: Any) -> Any:
    """Macht Daten JSON-tauglich: NaN/Infinity -> null, bytes -> Hex, unbekannte Typen -> Text."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, (str, int, bool)) or obj is None:
        return obj
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (bytes, bytearray, memoryview)):
        return bytes(obj).hex()
    return str(obj)


def parse_body(raw: bytes | None) -> Any:
    if raw is None or raw == b"":
        return None
    if len(raw) > MAX_BODY:
        raise ApiError(413, "too_large", "request body too large")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ApiError(400, "bad_json", "request body is not valid JSON") from None


def extract_token(headers: dict[str, str] | None) -> str | None:
    if not headers:
        return None
    for k, v in headers.items():
        if k.lower() == "authorization" and isinstance(v, str):
            parts = v.split(None, 1)
            if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
                return parts[1].strip()
    return None


def match(method: str, path: str) -> tuple[Route | None, dict[str, str], list[str]]:
    """-> (Route, Pfadparameter, erlaubte Methoden fuer diesen Pfad)."""
    path = path.rstrip("/") or "/"
    allowed: list[str] = []
    for route, rx in _COMPILED:
        m = rx.match(path)
        if m:
            allowed.append(route.method)
            if route.method == method:
                return route, m.groupdict(), allowed
    return None, {}, allowed


async def _call(fn: Callable, *a: Any) -> Any:
    res = fn(*a)
    return await res if inspect.isawaitable(res) else res


async def handle_request(service: ApiService, method: str, path: str, *, query: dict[str, str] | None = None,
                         raw_body: bytes | None = None, headers: dict[str, str] | None = None, ip: str = "?",
                         host: str | None = None) -> tuple[int, Any, dict[str, str]]:
    """-> (HTTP-Status, JSON-Daten, Header). Wirft nie."""
    out_headers = dict(SECURITY_HEADERS)
    try:
        method = method.upper()
        route, params, allowed = match(method, path)
        if route is None:
            if allowed:
                out_headers["Allow"] = ", ".join(sorted(set(allowed)))
                raise ApiError(405, "method_not_allowed", f"{method} is not allowed here")
            raise ApiError(404, "not_found", "unknown endpoint")
        token = extract_token(headers)
        if route.auth:
            service.require_auth(token)
        body = parse_body(raw_body) if method in ("POST", "PUT") else None
        ctx = {"body": body, "ip": ip, "token": token, "host": host, "user": "admin", "query": dict(query or {})}
        args: list[Any] = []
        for a in route.args:
            args.append(params[a.split(":", 1)[1]] if a.startswith("path:") else ctx[a])
        if route.handler == "_live":
            result: Any = {"ok": True}
        else:
            result = await _call(getattr(service, route.handler), *args)
        return 200, jsonable(result), out_headers
    except ApiError as exc:
        return exc.status, jsonable(exc.to_dict()), out_headers
    except Exception:  # noqa: BLE001 - nie Details nach aussen geben
        log.exception("unhandled error in %s %s", method, path)
        return 500, {"error": "internal", "message": "internal error"}, out_headers
