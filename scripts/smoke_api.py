#!/usr/bin/env python3
"""Rauchtest der FastAPI-Schicht (backend/app/main.py). Diese Schicht konnte in der Entwicklungsumgebung nicht
ausgefuehrt werden. Vorbereitung bei dir:   pip install fastapi httpx uvicorn
Aufruf (im Projektordner):                  python scripts/smoke_api.py
Er startet die Anwendung im Speicher (mit Attrappen fuer Node und Pool), spricht sie ueber HTTP und WebSocket an
und beendet sich mit Fehlercode, wenn etwas nicht stimmt."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("common", "backend", "stratum", "tests"):
    sys.path.insert(0, os.path.join(ROOT, p))

try:
    from fastapi.testclient import TestClient
except ImportError:
    sys.exit("fastapi/httpx fehlen: pip install fastapi httpx uvicorn")

from api_env import PW, Env          # noqa: E402
from app.main import create_app      # noqa: E402
from app.ws import Hub               # noqa: E402

failures = []


def check(name, cond, info=""):
    print(("OK    " if cond else "FEHLER"), name, info if not cond else "")
    if not cond:
        failures.append(name)


env = Env()
hub = Hub()
app = create_app(env.service, hub, static_dir=None)
client = TestClient(app)

check("Lebenszeichen ohne Anmeldung", client.get("/api/health/live").json() == {"ok": True})
check("Zustand: Einrichtung noetig", client.get("/api/auth/state").json()["setup_required"] is True)
check("geschuetzter Pfad vor Einrichtung gesperrt", client.get("/api/overview").status_code == 403)
code = env.auth.ensure_setup_code()
check("Einrichtung mit Code", client.post("/api/auth/setup", json={"password": PW, "setup_code": code}).status_code == 200)
check("Anmeldung mit falschem Passwort", client.post("/api/auth/login", json={"password": "wrong password!"}).status_code == 401)
r = client.post("/api/auth/login", json={"password": PW})
check("Anmeldung", r.status_code == 200)
auth = {"Authorization": "Bearer " + r.json()["token"]}
check("ohne Token gesperrt", client.get("/api/overview").status_code == 401)
check("Uebersicht mit Token", client.get("/api/overview", headers=auth).status_code == 200)
check("Sicherheits-Header", client.get("/api/overview", headers=auth).headers.get("x-content-type-options") == "nosniff")
check("unbekannter Pfad 404", client.get("/api/gibtsnicht", headers=auth).status_code == 404)
check("falsche Methode 405", client.delete("/api/settings", headers=auth).status_code == 405)
check("kaputtes JSON 400", client.put("/api/settings", content=b"{kaputt", headers=auth).status_code == 400)
check("Einstellung aendern", client.put("/api/settings", json={"settings": {"stratum_port": 4000}}, headers=auth).status_code == 200)
check("ueberlanger Body 413", client.put("/api/settings", content=b"x" * 1_200_000, headers={**auth, "content-length": "1200000"}).status_code == 413)
check("keine Swagger-Seite", client.get("/docs").status_code in (404, 405))

with client.websocket_connect("/ws") as ws:
    ws.send_json({"token": auth["Authorization"].split()[1]})
    hub.publish("overview", {"hello": "world"})
    msg = ws.receive_json()
    check("WebSocket liefert Nachrichten", msg == {"topic": "overview", "data": {"hello": "world"}}, msg)
try:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"token": "falsch"})
        ws.receive_json()
    check("WebSocket mit falschem Token abgewiesen", False)
except Exception:
    check("WebSocket mit falschem Token abgewiesen", True)

env.close()
print("\n%d Fehler" % len(failures) if failures else "\nAlles in Ordnung")
sys.exit(1 if failures else 0)
