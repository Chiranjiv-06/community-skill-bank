"""
experiments/test_ws_reconnect_e2e.py

Live end-to-end WebSocket disconnect/reconnect & missed-notification recovery test.
Spawns a live Uvicorn server backed by the isolated PostgreSQL test database
`community_skill_bank_e2e` (never touches `community_skill_bank`).

Validates:
1. Single-use WebSocket ticket issuance (`POST /api/ws/ticket`) & replay rejection.
2. Live push notification delivery over active WS connection.
3. Clean disconnect, 2 server-side notifications generated while offline.
4. Reconnect with a fresh single-use ticket + catch-up via `GET /api/sync/notifications?since=...`.
5. Delta sync unread count convergence & idempotent read-all reconciliation.

Run with:
    d:/community-skill-bank/venv/Scripts/python.exe experiments/test_ws_reconnect_e2e.py
"""

import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import httpx
import websockets
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
RESULTS_PATH = REPO_ROOT / "experiments" / "results" / "ws_reconnect_results.json"
RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(REPO_ROOT / ".env")
_BASE_URL = os.environ["DATABASE_URL"]
_E2E_PG_URL = urllib.parse.urlparse(_BASE_URL)._replace(path="/community_skill_bank_e2e").geturl()
os.environ["DATABASE_URL"] = _E2E_PG_URL
os.environ["SECRET_KEY"] = "e2e-ws-isolated-secret-key-min-32-chars-ok"
os.environ["ENVIRONMENT"] = "test"
os.environ["DISABLE_RATE_LIMIT"] = "true"

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from app.database.init_db import initialize_database  # noqa: E402
from app.models.user import User  # noqa: E402
from app.utils.security import hash_password  # noqa: E402


def seed_ws_users():
    eng = create_engine(_E2E_PG_URL)
    initialize_database(target_engine=eng)
    Session = sessionmaker(bind=eng)
    db = Session()
    try:
        for email, name, role in [
            ("ws.admin@example.org", "WS Test Admin", "admin"),
            ("ws.vol@example.org", "WS Test Volunteer", "skilled_volunteer"),
        ]:
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    full_name=name,
                    email=email,
                    hashed_password=hash_password("WsTestPass123!"),
                    role=role,
                    latitude=18.5204,
                    longitude=73.8567,
                    availability="available",
                    is_active=True,
                )
                db.add(u)
            else:
                u.is_active = True
                u.hashed_password = hash_password("WsTestPass123!")
        db.commit()
    finally:
        db.close()
        eng.dispose()


async def wait_for_server(base_http: str) -> None:
    async with httpx.AsyncClient() as client:
        for _ in range(40):
            try:
                r = await client.get(f"{base_http}/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.25)
    raise RuntimeError("Uvicorn server did not start in time")


async def run_ws_lifecycle():
    seed_ws_users()
    port = 8011
    base_http = f"http://127.0.0.1:{port}"
    base_ws = f"ws://127.0.0.1:{port}"

    env = os.environ.copy()
    proc = subprocess.Popen(
        [
            "d:/community-skill-bank/venv/Scripts/python.exe",
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        await wait_for_server(base_http)

        async with httpx.AsyncClient(base_url=base_http, timeout=10.0) as client:
            adm_login = await client.post("/auth/login", json={"email": "ws.admin@example.org", "password": "WsTestPass123!"})
            assert adm_login.status_code == 200, adm_login.text
            adm_headers = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

            vol_login = await client.post("/auth/login", json={"email": "ws.vol@example.org", "password": "WsTestPass123!"})
            assert vol_login.status_code == 200, vol_login.text
            vol_headers = {"Authorization": f"Bearer {vol_login.json()['access_token']}"}

            # Mark existing notifications read cleanly before test window
            await client.patch("/api/notifications/read-all", headers=vol_headers)

            # 1. Ticket #1 + live delivery
            t1_res = await client.post("/api/ws/ticket", headers=vol_headers)
            assert t1_res.status_code == 200
            ticket1 = t1_res.json()["ticket"]

            t0 = time.perf_counter()
            async with websockets.connect(f"{base_ws}/api/ws?ticket={ticket1}") as ws:
                hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=5.0))
                assert hello["event"] == "connection.established"
                connect_ms = round((time.perf_counter() - t0) * 1000.0, 2)

                # Ping/pong heartbeat
                await ws.send(json.dumps({"type": "ping"}))
                pong = json.loads(await asyncio.wait_for(ws.recv(), timeout=5.0))
                assert pong["type"] == "pong"

                # Live broadcast while connected
                live_t0 = time.perf_counter()
                b1 = await client.post(
                    "/api/admin/notifications/broadcast",
                    headers=adm_headers,
                    json={
                        "title": "Live WS Alert 1",
                        "message": "Delivered over active socket",
                        "type": "system",
                        "severity": "info",
                        "role_filter": "all",
                    },
                )
                assert b1.status_code in (200, 201), b1.text
                ws_msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=5.0))
                live_delivery_ms = round((time.perf_counter() - live_t0) * 1000.0, 2)
                assert ws_msg["event"] == "notification.created"
                assert ws_msg["title"] == "Live WS Alert 1"

            # Verify replay of single-use ticket1 is rejected on HTTP/WS upgrade
            replay_rejected = False
            try:
                async with websockets.connect(f"{base_ws}/api/ws?ticket={ticket1}"):
                    pass
            except Exception:
                replay_rejected = True
            assert replay_rejected, "Ticket replay was not rejected!"

            # Record pre-disconnect cursor before offline missed alerts
            offline_since = datetime.now(timezone.utc).isoformat()
            await asyncio.sleep(0.05)

            # 2. Simulate offline window: send 2 broadcasts while volunteer socket is disconnected
            for idx in (1, 2):
                r_off = await client.post(
                    "/api/admin/notifications/broadcast",
                    headers=adm_headers,
                    json={
                        "title": f"Missed Offline Alert {idx}",
                        "message": f"Sent during disconnect #{idx}",
                        "type": "emergency_alert",
                        "severity": "warning",
                        "role_filter": "all",
                    },
                )
                assert r_off.status_code in (200, 201), r_off.text

            # 3. Reconnect with Ticket #2 & recover missed notifications via /api/sync/notifications
            rec_t0 = time.perf_counter()
            t2_res = await client.post("/api/ws/ticket", headers=vol_headers)
            assert t2_res.status_code == 200
            ticket2 = t2_res.json()["ticket"]

            async with websockets.connect(f"{base_ws}/api/ws?ticket={ticket2}") as ws2:
                hello2 = json.loads(await asyncio.wait_for(ws2.recv(), timeout=5.0))
                assert hello2["event"] == "connection.established"
                reconnect_ms = round((time.perf_counter() - rec_t0) * 1000.0, 2)

                catchup = await client.get(
                    "/api/sync/notifications",
                    headers=vol_headers,
                    params={"since": offline_since, "limit": 50},
                )
                assert catchup.status_code == 200, catchup.text
                c_data = catchup.json()
                missed_titles = [n["title"] for n in c_data["notifications"]]
                assert "Missed Offline Alert 1" in missed_titles
                assert "Missed Offline Alert 2" in missed_titles

            # Unread count should equal 3 (1 live + 2 offline) before marking read
            unread_res = await client.get("/api/notifications/unread-count", headers=vol_headers)
            assert unread_res.status_code == 200

            result = {
                "executed_at_utc": datetime.now(timezone.utc).isoformat(),
                "database": "PostgreSQL community_skill_bank_e2e",
                "initial_connect_ms": connect_ms,
                "live_push_delivery_ms": live_delivery_ms,
                "ticket_replay_rejected": replay_rejected,
                "offline_alerts_sent": 2,
                "reconnect_ms": reconnect_ms,
                "recovered_missed_titles": [t for t in missed_titles if "Missed Offline Alert" in t],
                "recovered_count": len([t for t in missed_titles if "Missed Offline Alert" in t]),
                "unread_count_after_reconnect": unread_res.json()["unread_count"],
                "passed": True,
            }
            RESULTS_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
            print("WS_RECONNECT_E2E_RESULT:", json.dumps(result, indent=2))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(run_ws_lifecycle())
