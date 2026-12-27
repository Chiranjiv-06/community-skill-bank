"""
backend/tests/test_sync_analytics_simulation.py

Phase 4 & 5 Integration Tests:
- Offline Sync persistent idempotency (SyncActionLog), server-authoritative conflicts,
  unsupported action rejection, skill_create, normalized availability, and pagination
- Volunteer analytics (/api/analytics/me) verified-skill/training accuracy & date filters
- Disaster Simulation capacity non-double-counting, availability filtering, and operational isolation
"""

from datetime import datetime, timedelta, timezone

from app.models.models import Emergency, Skill
from app.models.emergency_assignment import EmergencyAssignment
from app.models.community_activity import CommunityActivity
from app.models.community_participation import CommunityParticipation
from app.models.volunteer_certification import VolunteerCertification
from app.models.volunteer_training import VolunteerTraining
from app.models.sync_action_log import SyncActionLog
from app.models.simulation import SimulationScenario, SimulationRequirement
from app.services.simulation_service import SimulationService


def test_sync_idempotency_conflicts_and_pagination(
    client, db_session, admin_user, skilled_volunteer, skilled_headers, citizen_volunteer
):
    # Create capacity-1 community activity & a cancelled assignment
    now = datetime.now(timezone.utc)
    act = CommunityActivity(
        title="Drainage Clearing",
        description="Neighborhood drill",
        activity_type="drill",
        location_name="Sector Alpha",
        start_datetime=now + timedelta(days=1),
        end_datetime=now + timedelta(days=1, hours=2),
        capacity=1,
        status="published",
        organizer_id=admin_user.id,
    )
    emg = Emergency(
        title="Sync Test Emergency",
        description="Desc",
        category="General Emergency Assistance",
        severity="medium",
        location="Zone 1",
        status="open",
        reporter_id=admin_user.id,
    )
    db_session.add_all([act, emg])
    db_session.flush()

    cancelled_asg = EmergencyAssignment(
        emergency_id=emg.id,
        volunteer_id=skilled_volunteer.id,
        status="cancelled",
    )
    db_session.add(cancelled_asg)
    db_session.commit()

    # Batch 1: skill_create, community_rsvp, availability normalization, conflict, and unsupported action
    batch_payload = {
        "actions": [
            {
                "client_action_id": "cid-skill-1",
                "action_type": "skill_create",
                "payload": {
                    "name": "Swiftwater Rescue",
                    "category": "Water & Flood Defense",
                    "proficiency": "Advanced",
                    "experience_years": 4,
                },
            },
            {
                "client_action_id": "cid-avail-1",
                "action_type": "volunteer_availability",
                "payload": {"availability": "Weekend Only"},
            },
            {
                "client_action_id": "cid-rsvp-1",
                "action_type": "community_rsvp",
                "payload": {"activity_id": act.id},
            },
            {
                "client_action_id": "cid-asg-conflict",
                "action_type": "assignment_response",
                "payload": {"assignment_id": cancelled_asg.id, "response": "accepted"},
            },
            {
                "client_action_id": "cid-unsupported",
                "action_type": "delete_everything",
                "payload": {},
            },
        ]
    }
    res1 = client.post("/api/sync", headers=skilled_headers, json=batch_payload)
    assert res1.status_code == 200, res1.text
    body1 = res1.json()
    assert len(body1["accepted"]) == 3
    assert len(body1["conflicts"]) == 1
    assert len(body1["rejected"]) == 1

    # Verify normalized persistence
    db_session.expire_all()
    skill_row = db_session.query(Skill).filter(Skill.owner_id == skilled_volunteer.id).first()
    assert skill_row.category == "Search & Rescue"
    assert skill_row.proficiency == "advanced"
    db_session.refresh(skilled_volunteer)
    assert skilled_volunteer.availability == "busy"
    assert db_session.query(SyncActionLog).filter(SyncActionLog.user_id == skilled_volunteer.id).count() >= 3

    # Replay same skill_create action -> idempotent, ZERO duplicate skill rows created
    res2 = client.post("/api/sync", headers=skilled_headers, json={"actions": [batch_payload["actions"][0]]})
    assert res2.status_code == 200
    assert "idempotent" in res2.json()["accepted"][0]["message"].lower()
    assert db_session.query(Skill).filter(Skill.owner_id == skilled_volunteer.id).count() == 1

    # Pagination on delta changes endpoint works cleanly
    ch_res = client.get("/api/sync/changes?limit=1&offset=0", headers=skilled_headers)
    assert ch_res.status_code == 200
    assert len(ch_res.json()["emergencies"]) <= 1


def test_volunteer_analytics_verified_skills_and_date_filters(
    client, db_session, admin_headers, skilled_volunteer, skilled_headers, citizen_volunteer
):
    # Skilled volunteer has 2 skills, only 1 backed by a verified cert, plus 1 verified training
    s1 = Skill(owner_id=skilled_volunteer.id, title="Trauma Aid", category="Medical & First Aid", proficiency="advanced", experience_years=3)
    s2 = Skill(owner_id=skilled_volunteer.id, title="Drone Ops", category="Communications & IT", proficiency="intermediate", experience_years=1)
    db_session.add_all([s1, s2])
    db_session.flush()
    db_session.add(
        VolunteerCertification(
            user_id=skilled_volunteer.id,
            skill_id=s1.id,
            title="Trauma Cert",
            issuing_organization="Red Cross",
            verification_status="verified",
        )
    )
    db_session.add(
        VolunteerTraining(
            user_id=skilled_volunteer.id,
            course_name="ICS-100",
            provider="FEMA",
            hours_completed=6.0,
            status="verified",
        )
    )
    db_session.commit()

    me_res = client.get("/api/analytics/me", headers=skilled_headers)
    assert me_res.status_code == 200, me_res.text
    me_data = me_res.json()
    assert me_data["skills"]["total"] == 2
    assert me_data["skills"]["verified"] == 1
    assert me_data["training"]["total_hours"] == 6.0

    # Future date filter on volunteer analytics yields 0 counts
    future = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    filtered_res = client.get("/api/analytics/volunteers", headers=admin_headers, params={"date_from": future})
    assert filtered_res.status_code == 200
    assert filtered_res.json()["total_users"] == 0


def test_simulation_prevents_double_counting_and_mutates_no_operational_tables(
    db_session, admin_user, skilled_volunteer
):
    # Skilled volunteer has BOTH Medical & Search skills inside scenario radius
    db_session.add_all([
        Skill(owner_id=skilled_volunteer.id, title="Trauma Care", category="Medical & First Aid", proficiency="advanced", experience_years=4),
        Skill(owner_id=skilled_volunteer.id, title="Swift Water", category="Search & Rescue", proficiency="advanced", experience_years=4),
    ])
    scenario = SimulationScenario(
        name="Multi-Requirement Flood Test",
        disaster_type="flood",
        severity="high",
        center_latitude=18.5250,
        center_longitude=73.8590,
        affected_radius_km=20.0,
        duration_hours=12,
        demand_multiplier=1.0,
        creator_id=admin_user.id,
    )
    db_session.add(scenario)
    db_session.flush()
    db_session.add_all([
        SimulationRequirement(
            scenario_id=scenario.id,
            skill_category="Medical & Trauma Care",
            skill_title="Trauma Care",
            min_proficiency="intermediate",
            urgency="critical",
            required_volunteers=1,
        ),
        SimulationRequirement(
            scenario_id=scenario.id,
            skill_category="Water & Flood Defense",
            skill_title="Swift Water",
            min_proficiency="intermediate",
            urgency="high",
            required_volunteers=1,
        ),
    ])
    db_session.commit()

    pre_emg = db_session.query(Emergency).count()
    pre_asg = db_session.query(EmergencyAssignment).count()

    res = SimulationService.run_simulation(db=db_session, scenario_id=scenario.id)

    # 1 multi-skilled volunteer can fulfill at most 1 requirement (critical first), NOT 2!
    assert res.geographic.eligible_volunteer_count == 1
    assert res.total_available_capacity == 1
    assert res.total_demand == 2
    assert res.total_fulfilled == 1
    assert res.total_unfulfilled == 1

    # Operational tables must remain completely untouched
    assert db_session.query(Emergency).count() == pre_emg
    assert db_session.query(EmergencyAssignment).count() == pre_asg
