"""
backend/tests/test_auth_security.py

Phase 2 Security & Authentication regression tests:
- Real bcrypt password verification & non-synthetic JWT issuance
- Single-use expiring password reset token lifecycle
- Authenticated password change
- Admin user activation & rate limiting (HTTP 429)
- RBAC enforcement on users, skills, community activities, nearby-volunteers
- PII redaction on matching endpoints for unaccepted assignments
- Single-use WebSocket ticket issuance & replay rejection
"""

from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.models.models import Emergency, Skill
from app.models.emergency_requirement import EmergencyRequirement
from app.models.password_reset_token import PasswordResetToken
from app.utils import rate_limit as rate_limit_mod
from app.utils.security import hash_reset_token


def test_register_and_login_issue_real_jwt(client):
    reg_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Responder",
            "email": "priya@example.org",
            "password": "StrongPassword123!",
            "phone": "555-0199",
            "location": "North District",
            "role": "volunteer",
        },
    )
    assert reg_res.status_code in (200, 201), reg_res.text
    reg_data = reg_res.json()
    assert reg_data["email"] == "priya@example.org"
    assert "access_token" not in reg_data

    login_res = client.post(
        "/auth/login",
        json={"email": "PRIYA@example.org", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    assert not token.startswith("dev-token-")
    assert len(token.split(".")) == 3

    me_res = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "priya@example.org"


def test_inactive_user_blocked_from_login(client, db_session, skilled_volunteer):
    skilled_volunteer.is_active = False
    db_session.commit()

    res = client.post(
        "/auth/login",
        json={"email": skilled_volunteer.email, "password": "VolunteerPass123!"},
    )
    assert res.status_code == 403


def test_verified_single_use_password_reset_and_change_password(client, db_session, skilled_volunteer, monkeypatch):
    # Unconfigured SMTP must explicitly fail closed with HTTP 503
    monkeypatch.delenv("ENABLE_PASSWORD_RESET_EMAIL", raising=False)
    monkeypatch.delenv("SMTP_HOST", raising=False)
    disabled_res = client.post("/api/auth/forgot-password", json={"email": skilled_volunteer.email})
    assert disabled_res.status_code == 503

    # With SMTP explicitly enabled, non-enumerating 200 returned & email sent
    sent_messages = []
    monkeypatch.setenv("ENABLE_PASSWORD_RESET_EMAIL", "true")
    monkeypatch.setenv("SMTP_HOST", "localhost")
    monkeypatch.setattr(
        "app.api.auth_routes.send_password_reset_email",
        lambda recipient, token, ttl_minutes=15: sent_messages.append((recipient, token, ttl_minutes)),
    )

    anon_res = client.post("/api/auth/forgot-password", json={"email": "nobody@example.org"})
    assert anon_res.status_code == 200
    assert len(sent_messages) == 0

    forgot_res = client.post("/api/auth/forgot-password", json={"email": skilled_volunteer.email})
    assert forgot_res.status_code == 200
    assert len(sent_messages) == 1
    dispatched_raw_token = sent_messages[0][1]
    tokens = db_session.query(PasswordResetToken).filter(PasswordResetToken.user_id == skilled_volunteer.id).all()
    assert len(tokens) == 1
    assert tokens[0].used_at is None

    # Wrong token fails cleanly
    bad_reset = client.post(
        "/api/auth/reset-password",
        json={"token": "invalid-token-xyz", "new_password": "NewPassword456!"},
    )
    assert bad_reset.status_code == 400

    # Valid dispatched token resets password once
    ok_reset = client.post(
        "/api/auth/reset-password",
        json={"token": dispatched_raw_token, "new_password": "NewPassword456!"},
    )
    assert ok_reset.status_code == 200

    # Token reuse must fail
    replay_reset = client.post(
        "/api/auth/reset-password",
        json={"token": dispatched_raw_token, "new_password": "AnotherPassword789!"},
    )
    assert replay_reset.status_code == 400

    # Login succeeds with new password
    login_res = client.post(
        "/auth/login",
        json={"email": skilled_volunteer.email, "password": "NewPassword456!"},
    )
    assert login_res.status_code == 200
    jwt_token = login_res.json()["access_token"]

    # Authenticated password change verifies current password
    bad_chg = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {jwt_token}"},
        json={"current_password": "WrongCurrentPassword", "new_password": "FinalPassword999!"},
    )
    assert bad_chg.status_code == 400

    ok_chg = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {jwt_token}"},
        json={"current_password": "NewPassword456!", "new_password": "FinalPassword999!"},
    )
    assert ok_chg.status_code == 200


def test_rate_limiting_enforced_when_enabled(client, skilled_volunteer, monkeypatch):
    monkeypatch.setenv("DISABLE_RATE_LIMIT", "false")
    rate_limit_mod.rate_limiter.reset()
    try:
        statuses = []
        for _ in range(21):
            r = client.post(
                "/auth/login",
                json={"email": skilled_volunteer.email, "password": "WrongPassword!"},
            )
            statuses.append(r.status_code)
        assert 429 in statuses, f"Expected HTTP 429 rate limit, got {statuses}"
    finally:
        rate_limit_mod.rate_limiter.reset()
        monkeypatch.setenv("DISABLE_RATE_LIMIT", "true")


def test_rbac_protected_endpoints_and_pii_redaction(
    client, db_session, admin_user, admin_headers, skilled_volunteer, skilled_headers, citizen_volunteer, citizen_headers
):
    # Unauthenticated list checks must be 401
    assert client.get("/api/skills/").status_code == 401
    assert client.get("/api/community/activities").status_code == 401

    # Non-admin cannot create users or deactivate accounts
    assert (
        client.post(
            "/api/users/",
            headers=skilled_headers,
            json={"full_name": "Rogue", "email": "rogue@x.org", "password": "Password123!"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/admin/users/{citizen_volunteer.id}/status",
            headers=skilled_headers,
            json={"is_active": False},
        ).status_code
        == 403
    )

    # Create emergency + requirement reported by admin
    emg = Emergency(
        title="Sector Flood",
        description="Flash flood near bridge",
        category="Search & Rescue",
        severity="high",
        location="Sector Alpha",
        latitude=18.5210,
        longitude=73.8570,
        status="open",
        reporter_id=admin_user.id,
    )
    db_session.add(emg)
    db_session.flush()
    db_session.add(
        EmergencyRequirement(
            emergency_id=emg.id,
            skill_category="Medical & First Aid",
            skill_title="Trauma First Aid",
            min_volunteers_needed=1,
            min_proficiency="intermediate",
            urgency="high",
        )
    )
    db_session.add(
        Skill(
            owner_id=skilled_volunteer.id,
            title="Trauma First Aid",
            category="Medical & First Aid",
            experience_years=5,
            proficiency="advanced",
        )
    )
    db_session.commit()

    # Citizen volunteer (not reporter, not admin) cannot query nearby-volunteers coordinates
    assert (
        client.get(f"/api/emergencies/{emg.id}/nearby-volunteers", headers=citizen_headers).status_code == 403
    )

    # Admin receives full match details
    admin_matches = client.get(f"/api/emergencies/{emg.id}/match-volunteers", headers=admin_headers)
    assert admin_matches.status_code == 200
    assert admin_matches.json()["matches"][0]["phone"] == "555-0101"

    # Reporter (non-admin volunteer reporting their own emergency) has unaccepted volunteer phone/email redacted
    vol_emg = Emergency(
        title="Citizen Report",
        description="Localized power line",
        category="Technical, Electrical & Mechanics",
        severity="medium",
        location="Sector Alpha",
        latitude=18.5210,
        longitude=73.8570,
        status="open",
        reporter_id=citizen_volunteer.id,
    )
    db_session.add(vol_emg)
    db_session.flush()
    db_session.add(
        EmergencyRequirement(
            emergency_id=vol_emg.id,
            skill_category="Medical & First Aid",
            skill_title="Trauma First Aid",
            min_volunteers_needed=1,
            min_proficiency="intermediate",
            urgency="medium",
        )
    )
    db_session.commit()

    rep_matches = client.get(f"/api/emergencies/{vol_emg.id}/match-volunteers", headers=citizen_headers)
    assert rep_matches.status_code == 200
    m = rep_matches.json()["matches"][0]
    assert m["phone"] is None
    assert m["email"] is None


def test_websocket_single_use_ticket_and_replay_rejection(client, skilled_headers):
    # Obtain single-use ticket
    t_res = client.post("/api/ws/ticket", headers=skilled_headers)
    assert t_res.status_code == 200
    ticket = t_res.json()["ticket"]

    # First connection with valid ticket succeeds
    with client.websocket_connect(f"/api/ws?ticket={ticket}") as ws:
        hello = ws.receive_json()
        assert hello["event"] == "connection.established"
        ws.send_json({"type": "ping"})
        pong = ws.receive_json()
        assert pong["type"] == "pong"

    # Reusing the same ticket must fail (WebSocket disconnect/deny)
    rejected = False
    try:
        with client.websocket_connect(f"/api/ws?ticket={ticket}"):
            pass
    except Exception:
        rejected = True
    assert rejected, "Expected single-use WebSocket ticket replay to be rejected"
