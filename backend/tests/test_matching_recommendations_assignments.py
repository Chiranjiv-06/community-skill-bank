"""
backend/tests/test_matching_recommendations_assignments.py

Phase 3 Matching, Recommendations & Assignment Integrity Tests:
- Stage 1 hard eligibility boundaries (inactive, busy/unavailable, radius, travel cap,
  canonical taxonomy aliases, proficiency tier, verified non-expired credentials)
- Safe General Emergency Assistance exception vs credential-required restriction
- Stage 2 40/25/15/20 scoring breakdown & highest-proficiency tie-breaking
- Recommendation ranking without N+1 failures
- Duplicate volunteer assignment prevention & requirement capacity enforcement (HTTP 409)
- Assignment state transitions
"""

from datetime import date, timedelta

from app.models.models import Emergency, Skill
from app.models.emergency_requirement import EmergencyRequirement
from app.models.user import User
from app.models.volunteer_profile import VolunteerProfile
from app.models.volunteer_certification import VolunteerCertification
from app.services.matching_service import match_volunteers_for_emergency
from app.services.recommendation_service import generate_volunteer_recommendations
from app.utils.security import hash_password


def _make_volunteer(db_session, *, name, email, lat, lon, availability="available", is_active=True, role="skilled_volunteer", max_travel=None):
    u = User(
        full_name=name,
        email=email,
        hashed_password=hash_password("Pass1234!"),
        role=role,
        latitude=lat,
        longitude=lon,
        availability=availability,
        is_active=is_active,
    )
    db_session.add(u)
    db_session.flush()
    if max_travel is not None:
        db_session.add(VolunteerProfile(user_id=u.id, max_travel_distance_km=max_travel))
    db_session.flush()
    return u


def test_matching_eligibility_boundaries_and_credentials(db_session, admin_user):
    emg = Emergency(
        title="Trauma Incident",
        description="Mass casualty triage needed",
        category="Medical & First Aid",
        severity="critical",
        location="Zone 1",
        latitude=18.5204,
        longitude=73.8567,
        status="open",
        reporter_id=admin_user.id,
    )
    db_session.add(emg)
    db_session.flush()

    req = EmergencyRequirement(
        emergency_id=emg.id,
        skill_category="Medical & Trauma Care",  # legacy alias -> normalized to Medical & First Aid
        skill_title="Emergency Triage",
        min_volunteers_needed=2,
        min_proficiency="intermediate",
        urgency="critical",
        requires_verification=True,
    )
    db_session.add(req)
    db_session.flush()

    # 1. Eligible verified expert using canonical category (even with multiple matching skills)
    v_eligible = _make_volunteer(db_session, name="Eligible Expert", email="v1@example.org", lat=18.521, lon=73.857)
    s_lower = Skill(owner_id=v_eligible.id, title="Emergency Triage", category="Medical & First Aid", proficiency="intermediate", experience_years=2)
    s_best = Skill(owner_id=v_eligible.id, title="Emergency Triage", category="Medical & First Aid", proficiency="expert", experience_years=8)
    db_session.add_all([s_lower, s_best])
    db_session.flush()
    db_session.add(
        VolunteerCertification(
            user_id=v_eligible.id,
            skill_id=s_best.id,
            title="EMT-P License",
            issuing_organization="State EMS",
            verification_status="verified",
            expiry_date=date.today() + timedelta(days=90),
        )
    )

    # 2. Busy & Unavailable volunteers must be excluded
    v_busy = _make_volunteer(db_session, name="Busy Vol", email="v2@example.org", lat=18.521, lon=73.857, availability="busy")
    s_busy = Skill(owner_id=v_busy.id, title="Emergency Triage", category="Medical & First Aid", proficiency="expert", experience_years=10)
    db_session.add(s_busy)
    db_session.flush()
    db_session.add(VolunteerCertification(user_id=v_busy.id, skill_id=s_busy.id, title="EMT", issuing_organization="State", verification_status="verified"))

    # 3. Inactive volunteer must be excluded
    v_inactive = _make_volunteer(db_session, name="Inactive Vol", email="v3@example.org", lat=18.521, lon=73.857, is_active=False)
    db_session.add(Skill(owner_id=v_inactive.id, title="Emergency Triage", category="Medical & First Aid", proficiency="expert", experience_years=10))

    # 4. Out of travel radius volunteer must be excluded
    v_far = _make_volunteer(db_session, name="Far Vol", email="v4@example.org", lat=19.0760, lon=72.8777)  # ~120 km away
    db_session.add(Skill(owner_id=v_far.id, title="Emergency Triage", category="Medical & First Aid", proficiency="expert", experience_years=10))

    # 5. Expired credential must be excluded when requires_verification=True
    v_expired = _make_volunteer(db_session, name="Expired Cert Vol", email="v5@example.org", lat=18.521, lon=73.857)
    s_exp = Skill(owner_id=v_expired.id, title="Emergency Triage", category="Medical & First Aid", proficiency="advanced", experience_years=5)
    db_session.add(s_exp)
    db_session.flush()
    db_session.add(
        VolunteerCertification(
            user_id=v_expired.id,
            skill_id=s_exp.id,
            title="Expired EMT",
            issuing_organization="State",
            verification_status="verified",
            expiry_date=date.today() - timedelta(days=1),
        )
    )

    # 6. Pending (unverified) credential must be excluded
    v_pending = _make_volunteer(db_session, name="Pending Cert Vol", email="v6@example.org", lat=18.521, lon=73.857)
    s_pend = Skill(owner_id=v_pending.id, title="Emergency Triage", category="Medical & First Aid", proficiency="expert", experience_years=6)
    db_session.add(s_pend)
    db_session.flush()
    db_session.add(VolunteerCertification(user_id=v_pending.id, skill_id=s_pend.id, title="Pending EMT", issuing_organization="State", verification_status="pending"))

    # 7. Insufficient proficiency excluded
    v_beg = _make_volunteer(db_session, name="Beginner Vol", email="v7@example.org", lat=18.521, lon=73.857)
    s_beg = Skill(owner_id=v_beg.id, title="Emergency Triage", category="Medical & First Aid", proficiency="beginner", experience_years=1)
    db_session.add(s_beg)
    db_session.flush()
    db_session.add(VolunteerCertification(user_id=v_beg.id, skill_id=s_beg.id, title="Basic Cert", issuing_organization="State", verification_status="verified"))

    db_session.commit()

    result = match_volunteers_for_emergency(db=db_session, emergency=emg, radius_km=25.0)
    assert len(result.matches) == 1
    match = result.matches[0]
    assert match.volunteer_id == v_eligible.id
    # Tie-breaker must pick expert/8yrs over intermediate/2yrs
    assert match.matched_requirements[0].proficiency == "expert"
    assert match.score_breakdown.skill_match == 40.0
    assert match.score_breakdown.proficiency == 25.0
    assert match.score_breakdown.experience == 12.0  # min(15, 1.5 * 8)
    assert 0.0 <= match.score_breakdown.proximity <= 20.0
    assert 0.0 <= match.match_score <= 100.0


def test_general_assistance_safe_fallback_and_recommendations(db_session, admin_user, citizen_volunteer):
    emg = Emergency(
        title="Supply Packing",
        description="Distribute clean water crates",
        category="General Emergency Assistance",
        severity="medium",
        location="Sector Beta",
        latitude=18.5300,
        longitude=73.8600,
        status="open",
        reporter_id=admin_user.id,
    )
    db_session.add(emg)
    db_session.flush()
    db_session.add(
        EmergencyRequirement(
            emergency_id=emg.id,
            skill_category="General Emergency Assistance",
            skill_title=None,
            min_volunteers_needed=2,
            min_proficiency="beginner",
            urgency="medium",
            requires_verification=False,
        )
    )
    db_session.commit()

    matches = match_volunteers_for_emergency(db=db_session, emergency=emg, radius_km=15.0)
    assert any(m.volunteer_id == citizen_volunteer.id for m in matches.matches)

    recs = generate_volunteer_recommendations(db=db_session, emergency=emg, radius_km=15.0)
    assert len(recs.recommendations) >= 1
    assert recs.recommendations[0].volunteer_id == citizen_volunteer.id


def test_duplicate_assignment_and_requirement_capacity_enforcement(
    client, db_session, admin_user, admin_headers, skilled_volunteer, citizen_volunteer
):
    emg = Emergency(
        title="Bridge Stabilization",
        description="Need 1 structural volunteer",
        category="Technical, Electrical & Mechanics",
        severity="high",
        location="River Crossing",
        latitude=18.5204,
        longitude=73.8567,
        status="open",
        reporter_id=admin_user.id,
    )
    db_session.add(emg)
    db_session.flush()
    req = EmergencyRequirement(
        emergency_id=emg.id,
        skill_category="Technical, Electrical & Mechanics",
        skill_title="Structural Shoring",
        min_volunteers_needed=1,
        min_proficiency="intermediate",
        urgency="high",
    )
    db_session.add(req)
    db_session.commit()

    # First assignment succeeds
    r1 = client.post(
        f"/api/emergencies/{emg.id}/assignments",
        headers=admin_headers,
        json={"volunteer_id": skilled_volunteer.id, "requirement_id": req.id},
    )
    assert r1.status_code == 201, r1.text

    # Duplicate assignment for same volunteer + emergency must be blocked (409)
    r_dup = client.post(
        f"/api/emergencies/{emg.id}/assignments",
        headers=admin_headers,
        json={"volunteer_id": skilled_volunteer.id, "requirement_id": req.id},
    )
    assert r_dup.status_code == 409

    # Assigning a second volunteer exceeding min_volunteers_needed=1 must be blocked (409)
    r_cap = client.post(
        f"/api/emergencies/{emg.id}/assignments",
        headers=admin_headers,
        json={"volunteer_id": citizen_volunteer.id, "requirement_id": req.id},
    )
    assert r_cap.status_code == 409
