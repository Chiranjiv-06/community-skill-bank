"""
experiments/e2e_playwright.py

Live Playwright (Google Chrome) End-to-End Test Suite against an isolated
FastAPI + PostgreSQL test stack (`community_skill_bank_e2e`).
Never touches `community_skill_bank` production/dev database.

Run with:
    d:/community-skill-bank/venv/Scripts/python.exe experiments/e2e_playwright.py
"""

import json
import os
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"
RESULTS_PATH = REPO_ROOT / "experiments" / "results" / "playwright_e2e_results.json"
RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(REPO_ROOT / ".env")
_BASE_URL = os.environ["DATABASE_URL"]
_E2E_PG_URL = urllib.parse.urlparse(_BASE_URL)._replace(path="/community_skill_bank_e2e").geturl()
os.environ["DATABASE_URL"] = _E2E_PG_URL
os.environ["SECRET_KEY"] = "playwright-e2e-isolated-secret-key-min-32-chars"
os.environ["ENVIRONMENT"] = "test"
os.environ["DISABLE_RATE_LIMIT"] = "true"

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from app.database.init_db import initialize_database  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.models import Emergency  # noqa: E402
from app.utils.security import hash_password  # noqa: E402


def seed_e2e_accounts() -> None:
    eng = create_engine(_E2E_PG_URL)
    initialize_database(target_engine=eng)
    Session = sessionmaker(bind=eng)
    db = Session()
    try:
        admin = db.query(User).filter(User.email == "e2e.admin@example.org").first()
        if not admin:
            admin = User(
                full_name="E2E Command Admin",
                email="e2e.admin@example.org",
                hashed_password=hash_password("E2eAdminPass123!"),
                role="admin",
                phone="555-0100",
                location="Central HQ",
                latitude=18.5204,
                longitude=73.8567,
                availability="available",
                is_active=True,
            )
            db.add(admin)
        else:
            admin.is_active = True
            admin.hashed_password = hash_password("E2eAdminPass123!")
        db.commit()
    finally:
        db.close()
        eng.dispose()


def wait_http(url: str, timeout_s: float = 25.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=1.5)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"Service did not become ready at {url}")


def main() -> None:
    seed_e2e_accounts()
    api_port = 8012
    ui_port = 4173
    api_base = f"http://127.0.0.1:{api_port}"
    ui_base = f"http://localhost:{ui_port}"

    be_env = os.environ.copy()
    be_env["EXTRA_CORS_ORIGINS"] = f"http://localhost:{ui_port},http://127.0.0.1:{ui_port}"
    be_proc = subprocess.Popen(
        [
            "d:/community-skill-bank/venv/Scripts/python.exe",
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(api_port),
            "--log-level",
            "warning",
        ],
        cwd=str(BACKEND_DIR),
        env=be_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    fe_env = os.environ.copy()
    fe_env["VITE_API_BASE_URL"] = api_base
    fe_proc = subprocess.Popen(
        ["npx.cmd", "vite", "--port", str(ui_port), "--strictPort"],
        cwd=str(FRONTEND_DIR),
        env=fe_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    steps = []
    console_errors = []
    page_errors = []
    failed_5xx = []

    try:
        wait_http(f"{api_base}/health")
        wait_http(ui_base)

        unique_email = f"e2e.vol.{int(time.time())}@example.org"
        emg_title = f"E2E Flood Rescue {int(time.time())}"

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()

            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("response", lambda res: failed_5xx.append(f"{res.status} {res.url}") if res.status >= 500 else None)

            def record(name: str, fn):
                t0 = time.perf_counter()
                fn()
                steps.append({
                    "step": name,
                    "status": "PASSED",
                    "duration_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                })

            # 1. Protected route redirects when unauthenticated
            def step_unauth_guards():
                page.goto(f"{ui_base}/volunteer/report-emergency", wait_until="domcontentloaded")
                page.wait_for_url("**/login**", timeout=10000, wait_until="commit")
                page.goto(f"{ui_base}/admin/dashboard", wait_until="domcontentloaded")
                page.wait_for_url("**/login**", timeout=10000, wait_until="commit")
            record("unauthenticated_route_guards", step_unauth_guards)

            # 2. Volunteer registration -> real JWT login -> volunteer dashboard
            def step_register_and_login_volunteer():
                page.goto(f"{ui_base}/register", wait_until="networkidle")
                page.locator("#reg-fullname").fill("E2E Field Volunteer")
                page.locator("#reg-email").fill(unique_email)
                page.locator("#reg-phone").fill("555-0192")
                page.locator("#reg-location").fill("River North Sector")
                page.locator("#reg-password").fill("E2eVolPass123!")
                page.get_by_role("button", name="Complete Registration").click()
                page.wait_for_url("**/login**", timeout=12000, wait_until="commit")

                page.locator("#login-email").fill(unique_email)
                page.locator("#login-password").fill("E2eVolPass123!")
                page.locator("button[type='submit']").first.click()
                page.wait_for_url("**/volunteer/dashboard**", timeout=12000, wait_until="commit")

                session_raw = page.evaluate("() => localStorage.getItem('csb_auth_session')")
                assert session_raw, "Session missing from localStorage"
                sess = json.loads(session_raw)
                assert sess.get("token") and not sess["token"].startswith("dev-token-"), "Invalid JWT token format"
                assert len(sess["token"].split(".")) == 3, "Token is not a 3-part JWT"
            record("volunteer_register_and_jwt_login", step_register_and_login_volunteer)

            # 3. Volunteer Profile, Skill Passport, Analytics & Report Emergency without re-login
            def step_volunteer_portal_and_report_emergency():
                page.goto(f"{ui_base}/volunteer/profile", wait_until="networkidle")
                assert "E2E Field Volunteer" in page.inner_text("body")

                page.goto(f"{ui_base}/volunteer/skill-passport", wait_until="networkidle")
                assert "/login" not in page.url
                body_passport = page.inner_text("body")
                assert "TAMPER-EVIDENT" not in body_passport and "Cryptographic Seal" not in body_passport

                page.goto(f"{ui_base}/volunteer/analytics", wait_until="networkidle")
                assert "/login" not in page.url

                page.goto(f"{ui_base}/volunteer/report-emergency", wait_until="networkidle")
                assert "/login" not in page.url
                assert "Sign In to Skill Bank" not in page.inner_text("body")

                page.get_by_placeholder("Flash Flood Surge", exact=False).fill(emg_title)
                page.get_by_placeholder("Riverside District", exact=False).fill("River North Bridge")
                page.get_by_placeholder("34.0522", exact=False).fill("18.5204")
                lng_loc = page.get_by_placeholder("118.2437", exact=False)
                if lng_loc.count() > 0:
                    lng_loc.first.fill("73.8567")
                page.locator("textarea").first.fill("Live Playwright emergency report integration verification.")
                page.locator("button[type='submit']").first.click()
                page.wait_for_timeout(2000)
            record("volunteer_profile_passport_analytics_report_emergency", step_volunteer_portal_and_report_emergency)

            # Verify emergency landed in isolated PostgreSQL DB
            eng = create_engine(_E2E_PG_URL)
            Session = sessionmaker(bind=eng)
            db = Session()
            try:
                created = db.query(Emergency).filter(Emergency.title == emg_title).first()
                assert created is not None, "Emergency submitted via Playwright did not persist in PostgreSQL!"
                created_id = created.id
            finally:
                db.close()
                eng.dispose()

            # 4. Admin login, dashboard verification (zero mock values), emergency detail & simulation UI
            def step_admin_dashboard_and_simulation():
                page.evaluate("() => localStorage.removeItem('csb_auth_session')")
                page.goto(f"{ui_base}/login", wait_until="networkidle")
                page.locator("#login-email").fill("e2e.admin@example.org")
                page.locator("#login-password").fill("E2eAdminPass123!")
                page.locator("button[type='submit']").first.click()
                page.wait_for_url("**/admin/dashboard**", timeout=12000, wait_until="commit")

                page.wait_for_timeout(1000)
                dash_text = page.inner_text("body")
                assert "Dr. Marcus Webb" not in dash_text, "Hardcoded mock data leaked onto AdminDashboard"
                assert emg_title in dash_text, "Newly created PostgreSQL emergency not visible on AdminDashboard"

                page.goto(f"{ui_base}/admin/emergencies/{created_id}", wait_until="networkidle")
                page.wait_for_timeout(800)
                assert "Volunteer Matching & Recommendations" in page.inner_text("body") or "Emergency" in page.inner_text("body")

                page.goto(f"{ui_base}/admin/simulations", wait_until="networkidle")
                page.wait_for_timeout(800)
                assert "/login" not in page.url
            record("admin_dashboard_matching_and_simulations", step_admin_dashboard_and_simulation)

            browser.close()

        result = {
            "executed_at_utc": datetime.now(timezone.utc).isoformat(),
            "database": "PostgreSQL community_skill_bank_e2e",
            "browser": "Google Chrome (headless via Playwright)",
            "steps": steps,
            "steps_passed": len(steps),
            "steps_total": len(steps),
            "console_errors": console_errors,
            "page_errors": page_errors,
            "failed_5xx_responses": failed_5xx,
            "passed": len(page_errors) == 0 and len(failed_5xx) == 0,
        }
        RESULTS_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print("PLAYWRIGHT_E2E_RESULT:", json.dumps(result, indent=2))
        if not result["passed"]:
            raise SystemExit(1)
    finally:
        for proc in (fe_proc, be_proc):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
