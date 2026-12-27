"""
experiments/run_experiments.py

Reproducible Experimental Evaluation Suite for Community Skill Bank.
Runs exclusively against an isolated temporary SQLite database using fixed random seeds
(SEED = 42) and synthetic data — zero real user PII or production database access.

Execute with:
    d:/community-skill-bank/venv/Scripts/python.exe experiments/run_experiments.py
"""

import csv
import json
import math
import os
import platform
import random
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------------------
# Configure isolated environment BEFORE importing backend app
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
RESULTS_DIR = REPO_ROOT / "experiments" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BACKEND_DIR))

_EXP_TMP = tempfile.mkdtemp(prefix="csb_exp_")
_EXP_DB_PATH = str(Path(_EXP_TMP) / "experiments.db").replace("\\", "/")
os.environ["DATABASE_URL"] = f"sqlite:///{_EXP_DB_PATH}"
os.environ["SECRET_KEY"] = "experiment-isolated-secret-key-min-32-chars-ok"
os.environ["ENVIRONMENT"] = "test"
os.environ["DISABLE_RATE_LIMIT"] = "true"

import bcrypt  # noqa: E402
import fastapi  # noqa: E402
import pydantic  # noqa: E402
import sqlalchemy  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker, joinedload  # noqa: E402

from app.main import app  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.dependencies import get_db  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.models import Emergency, Skill  # noqa: E402
from app.models.emergency_requirement import EmergencyRequirement  # noqa: E402
from app.models.volunteer_profile import VolunteerProfile  # noqa: E402
from app.models.volunteer_certification import VolunteerCertification  # noqa: E402
from app.models.emergency_assignment import EmergencyAssignment  # noqa: E402
from app.models.community_activity import CommunityActivity  # noqa: E402
from app.models.simulation import SimulationScenario, SimulationRequirement  # noqa: E402
from app.models.sync_action_log import SyncActionLog  # noqa: E402
from app.services.location_service import (  # noqa: E402
    DEFAULT_MAX_TRAVEL_DISTANCE_KM,
    ELIGIBLE_VOLUNTEER_ROLES,
    haversine_distance,
    validate_coordinates,
)
from app.services.matching_service import match_volunteers_for_emergency  # noqa: E402
from app.services.recommendation_service import generate_volunteer_recommendations  # noqa: E402
from app.services.simulation_service import SimulationService  # noqa: E402
from app.utils.security import create_access_token, hash_password  # noqa: E402
from app.utils.taxonomy import (  # noqa: E402
    CANONICAL_SKILL_CATEGORIES,
    PROFICIENCY_TIERS,
    normalize_availability,
    normalize_category,
    normalize_proficiency,
)

SEED = 42
EPICENTER_LAT = 18.5204
EPICENTER_LON = 73.8567

SKILL_TITLES_BY_CATEGORY: Dict[str, List[str]] = {
    "Medical & First Aid": ["Trauma First Aid", "Emergency Triage", "CPR & AED"],
    "Search & Rescue": ["Urban Search & Rescue", "Swiftwater Rescue", "Rope Rescue"],
    "Firefighting & Hazard Control": ["Hazardous Materials", "Fire Suppression"],
    "Logistics & Transportation": ["Supply Convoy", "Forklift Operations"],
    "Technical, Electrical & Mechanics": ["Emergency Generator Repair", "Structural Shoring"],
    "Shelter & Food Management": ["Mass Shelter Intake", "Emergency Kitchen"],
    "Communications & IT": ["Amateur Radio Ops", "Field Mesh Networking"],
    "Psychological & Community Support": ["Psychological First Aid", "Community Evacuation"],
    "General Emergency Assistance": ["General Support", "Crowd Guidance"],
}

exp_engine = create_engine(
    f"sqlite:///{_EXP_DB_PATH}",
    connect_args={"check_same_thread": False},
)
ExpSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=exp_engine)


def override_get_db():
    db = ExpSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(s[int(k)], 3)
    return round(s[f] * (c - k) + s[c] * (k - f), 3)


def kendall_tau_b(rank_a: List[int], rank_b: List[int]) -> float:
    """Compute Kendall's tau-b between two permutations/rankings over identical IDs."""
    pos_b = {vid: idx for idx, vid in enumerate(rank_b)}
    n = len(rank_a)
    if n < 2:
        return 1.0
    concordant = 0
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            vi, vj = rank_a[i], rank_a[j]
            if pos_b[vi] < pos_b[vj]:
                concordant += 1
            else:
                discordant += 1
    denom = n * (n - 1) / 2
    return round((concordant - discordant) / denom, 4)


def spearman_rho(rank_a: List[int], rank_b: List[int]) -> float:
    """Compute Spearman rank correlation between two ID lists over identical IDs."""
    n = len(rank_a)
    if n < 2:
        return 1.0
    pos_a = {vid: idx for idx, vid in enumerate(rank_a)}
    pos_b = {vid: idx for idx, vid in enumerate(rank_b)}
    d2 = sum((pos_a[vid] - pos_b[vid]) ** 2 for vid in rank_a)
    return round(1.0 - (6.0 * d2) / (n * (n**2 - 1)), 4)


def populate_synthetic_cohort(db, n_volunteers: int, seed: int = SEED) -> Tuple[User, Emergency, Dict[str, Any]]:
    """
    Create an isolated deterministic cohort of `n_volunteers` synthetic responders
    around (EPICENTER_LAT, EPICENTER_LON), plus 1 admin and 1 benchmark emergency.
    """
    Base.metadata.drop_all(bind=exp_engine)
    Base.metadata.create_all(bind=exp_engine)

    rng = random.Random(seed + n_volunteers)
    pw_hash = hash_password("SyntheticBench123!")

    admin = User(
        full_name="Command Coordinator",
        email="cmd.bench@example.org",
        hashed_password=pw_hash,
        role="admin",
        phone="555-0000",
        location="Central Command",
        latitude=EPICENTER_LAT,
        longitude=EPICENTER_LON,
        availability="available",
        is_active=True,
    )
    db.add(admin)
    db.flush()

    stats = {"active": 0, "available": 0, "busy": 0, "unavailable": 0, "verified_certs": 0}
    today = date.today()

    proficiencies = ["beginner", "intermediate", "advanced", "expert"]
    prof_weights = [0.15, 0.40, 0.30, 0.15]

    users_batch: List[User] = []
    for i in range(n_volunteers):
        role = "skilled_volunteer" if rng.random() < 0.65 else "citizen_volunteer"
        is_active = rng.random() < 0.90
        avail_r = rng.random()
        if avail_r < 0.70:
            avail = "available"
        elif avail_r < 0.85:
            avail = "busy"
        else:
            avail = "unavailable"

        # Spatial spread up to ~55 km radius (~0.50 deg lat/lon)
        d_lat = rng.gauss(0.0, 0.18)
        d_lon = rng.gauss(0.0, 0.18)
        lat = max(-89.9, min(89.9, EPICENTER_LAT + d_lat))
        lon = max(-179.9, min(179.9, EPICENTER_LON + d_lon))

        if is_active:
            stats["active"] += 1
        stats[avail] += 1

        u = User(
            full_name=f"Responder {i+1:05d}",
            email=f"vol_{i+1:05d}@example.org",
            hashed_password=pw_hash,
            role=role,
            phone=f"555-{1000 + (i % 9000):04d}",
            location=f"Sector {(i % 12) + 1}",
            latitude=round(lat, 6),
            longitude=round(lon, 6),
            availability=avail,
            is_active=is_active,
        )
        users_batch.append(u)

    db.add_all(users_batch)
    db.flush()

    profiles_batch: List[VolunteerProfile] = []
    skills_batch: List[Skill] = []
    for idx, u in enumerate(users_batch):
        max_travel = rng.choice([10.0, 20.0, 35.0, 50.0, 75.0])
        profiles_batch.append(VolunteerProfile(user_id=u.id, max_travel_distance_km=max_travel))

        if u.role == "skilled_volunteer":
            n_skills = rng.choice([1, 2, 2, 3])
            chosen_cats = rng.sample(list(CANONICAL_SKILL_CATEGORIES[:-1]), k=n_skills)
            # Ensure roughly ~22% have Trauma First Aid so candidate pools are rich even at N=100
            if idx % 5 == 0 and "Medical & First Aid" not in chosen_cats:
                chosen_cats[0] = "Medical & First Aid"
            for cat in chosen_cats:
                title = "Trauma First Aid" if (cat == "Medical & First Aid" and idx % 3 == 0) else rng.choice(SKILL_TITLES_BY_CATEGORY[cat])
                prof = rng.choices(proficiencies, weights=prof_weights, k=1)[0]
                exp_yrs = rng.randint(0, 12)
                skills_batch.append(
                    Skill(
                        owner_id=u.id,
                        title=title,
                        category=cat,
                        experience_years=exp_yrs,
                        proficiency=prof,
                    )
                )

    db.add_all(profiles_batch)
    db.add_all(skills_batch)
    db.flush()

    certs_batch: List[VolunteerCertification] = []
    for sk in skills_batch:
        r = rng.random()
        if r < 0.55:
            certs_batch.append(
                VolunteerCertification(
                    user_id=sk.owner_id,
                    skill_id=sk.id,
                    title=f"{sk.title} Credential",
                    issuing_organization="Disaster Authority",
                    verification_status="verified",
                    expiry_date=today + timedelta(days=rng.randint(30, 730)),
                )
            )
            stats["verified_certs"] += 1
        elif r < 0.70:
            certs_batch.append(
                VolunteerCertification(
                    user_id=sk.owner_id,
                    skill_id=sk.id,
                    title=f"{sk.title} Credential",
                    issuing_organization="Disaster Authority",
                    verification_status="verified",
                    expiry_date=today - timedelta(days=rng.randint(1, 180)),
                )
            )
        elif r < 0.85:
            certs_batch.append(
                VolunteerCertification(
                    user_id=sk.owner_id,
                    skill_id=sk.id,
                    title=f"{sk.title} Credential",
                    issuing_organization="Disaster Authority",
                    verification_status="pending",
                )
            )

    db.add_all(certs_batch)

    emg = Emergency(
        title="Monsoon Bridge Trauma Response",
        description="Synthetic benchmark incident for latency & accuracy measurement",
        category="Medical & First Aid",
        severity="critical",
        location="Sector 1 Crossing",
        latitude=EPICENTER_LAT,
        longitude=EPICENTER_LON,
        status="open",
        reporter_id=admin.id,
    )
    db.add(emg)
    db.flush()

    db.add(
        EmergencyRequirement(
            emergency_id=emg.id,
            skill_category="Medical & First Aid",
            skill_title="Trauma First Aid",
            min_volunteers_needed=5,
            min_proficiency="intermediate",
            urgency="critical",
            requires_verification=True,
        )
    )
    db.commit()
    db.refresh(emg)
    return admin, emg, stats


def baseline_full_table_scan_match(db, emergency: Emergency, radius_km: float = 25.0) -> Tuple[int, int]:
    """
    Pre-remediation reference baseline: loads ALL volunteer users without SQL
    bounding-box prefilter or joinedload, triggering per-candidate checks in Python.
    Returns (candidates_scanned, qualified_count).
    """
    candidates = db.query(User).filter(User.role.in_(ELIGIBLE_VOLUNTEER_ROLES), User.is_active.is_(True)).all()
    qualified = 0
    for cand in candidates:
        if normalize_availability(cand.availability) in ("unavailable", "busy"):
            continue
        if not validate_coordinates(cand.latitude, cand.longitude):
            continue
        dist = haversine_distance(emergency.latitude, emergency.longitude, cand.latitude, cand.longitude)
        if dist > radius_km:
            continue
        prof = cand.volunteer_profile
        max_tr = prof.max_travel_distance_km if prof and prof.max_travel_distance_km else DEFAULT_MAX_TRAVEL_DISTANCE_KM
        if dist > max_tr:
            continue
        skills = cand.skills
        if any(s.category == "Medical & First Aid" and s.title == "Trauma First Aid" for s in skills):
            qualified += 1
    return len(candidates), qualified


def run_scalability_experiment() -> List[Dict[str, Any]]:
    scales = [100, 500, 1000, 5000, 10000]
    trials = 11
    warmup = 2
    rows: List[Dict[str, Any]] = []

    for n in scales:
        db = ExpSessionLocal()
        try:
            _admin, emg, cohort_stats = populate_synthetic_cohort(db, n, seed=SEED)

            # Warmup
            for _ in range(warmup):
                db.expire_all()
                baseline_full_table_scan_match(db, emg, radius_km=25.0)
                db.expire_all()
                match_volunteers_for_emergency(db=db, emergency=emg, radius_km=25.0, limit=50)
                db.expire_all()
                generate_volunteer_recommendations(db=db, emergency=emg, radius_km=25.0, limit=50)

            base_latencies: List[float] = []
            opt_latencies: List[float] = []
            rec_latencies: List[float] = []
            scanned_base = 0
            matches_opt = 0
            recs_count = 0

            for _ in range(trials):
                db.expire_all()
                t0 = time.perf_counter()
                scanned_base, _ = baseline_full_table_scan_match(db, emg, radius_km=25.0)
                base_latencies.append((time.perf_counter() - t0) * 1000.0)

                db.expire_all()
                t1 = time.perf_counter()
                m_res = match_volunteers_for_emergency(db=db, emergency=emg, radius_km=25.0, limit=50)
                opt_latencies.append((time.perf_counter() - t1) * 1000.0)
                matches_opt = m_res.total_matches

                db.expire_all()
                t2 = time.perf_counter()
                r_res = generate_volunteer_recommendations(db=db, emergency=emg, radius_km=25.0, limit=50)
                rec_latencies.append((time.perf_counter() - t2) * 1000.0)
                recs_count = r_res.total_recommendations

            base_p50 = percentile(base_latencies, 50)
            opt_p50 = percentile(opt_latencies, 50)
            speedup = round(base_p50 / max(0.001, opt_p50), 2)

            rows.append({
                "n_volunteers": n,
                "active_volunteers": cohort_stats["active"],
                "baseline_scanned": scanned_base,
                "matched_returned": matches_opt,
                "recommendations_returned": recs_count,
                "baseline_p50_ms": base_p50,
                "baseline_p95_ms": percentile(base_latencies, 95),
                "baseline_p99_ms": percentile(base_latencies, 99),
                "optimized_p50_ms": opt_p50,
                "optimized_p95_ms": percentile(opt_latencies, 95),
                "optimized_p99_ms": percentile(opt_latencies, 99),
                "recommendation_p50_ms": percentile(rec_latencies, 50),
                "recommendation_p95_ms": percentile(rec_latencies, 95),
                "recommendation_p99_ms": percentile(rec_latencies, 99),
                "speedup_factor": speedup,
            })
        finally:
            db.close()

    return rows


def run_correctness_experiment() -> List[Dict[str, Any]]:
    db = ExpSessionLocal()
    try:
        admin, emg, _ = populate_synthetic_cohort(db, 500, seed=SEED)
        today = date.today()
        radius_km = 20.0

        # Ground-truth oracle (verified non-expired cred, active, available, within radius & travel cap, tier >= intermediate)
        oracle_ids = set()
        all_vols = db.query(User).options(
            joinedload(User.skills),
            joinedload(User.volunteer_profile),
            joinedload(User.certifications_structured),
        ).filter(User.role.in_(ELIGIBLE_VOLUNTEER_ROLES)).all()

        for v in all_vols:
            if not v.is_active or normalize_availability(v.availability) != "available":
                continue
            if not validate_coordinates(v.latitude, v.longitude):
                continue
            d = haversine_distance(emg.latitude, emg.longitude, v.latitude, v.longitude)
            max_tr = v.volunteer_profile.max_travel_distance_km if v.volunteer_profile and v.volunteer_profile.max_travel_distance_km else DEFAULT_MAX_TRAVEL_DISTANCE_KM
            if d > radius_km or d > max_tr:
                continue
            certs = v.certifications_structured or []
            for sk in v.skills:
                if normalize_category(sk.category) == "Medical & First Aid" and sk.title.lower() == "trauma first aid":
                    if PROFICIENCY_TIERS.get(normalize_proficiency(sk.proficiency), 2) >= 2:
                        if any(c.verification_status == "verified" and (c.expiry_date is None or c.expiry_date >= today) and (c.skill_id is None or c.skill_id == sk.id) for c in certs):
                            oracle_ids.add(v.id)
                            break

        # 1. Baseline A: Naive Proximity (top 50 nearest users ignoring skills/availability/creds/travel_cap)
        prox_candidates = []
        for v in all_vols:
            if validate_coordinates(v.latitude, v.longitude):
                d = haversine_distance(emg.latitude, emg.longitude, v.latitude, v.longitude)
                if d <= radius_km:
                    prox_candidates.append((d, v.id))
        prox_candidates.sort()
        naive_prox_ids = [vid for _, vid in prox_candidates[:len(oracle_ids) or 20]]

        # 2. Baseline B: Keyword-Skill Only (matches category+title ignoring availability/radius/creds/proficiency)
        kw_ids = [
            v.id for v in all_vols
            if any(sk.category == "Medical & First Aid" and sk.title == "Trauma First Aid" for sk in v.skills)
        ]

        # 3. Remediated Engine
        m_res = match_volunteers_for_emergency(db=db, emergency=emg, radius_km=radius_km, limit=500)
        remediated_ids = [m.volunteer_id for m in m_res.matches]

        def score_method(name: str, predicted_ids: List[int]) -> Dict[str, Any]:
            pred_set = set(predicted_ids)
            tp = len(pred_set & oracle_ids)
            fp = len(pred_set - oracle_ids)
            fn = len(oracle_ids - pred_set)
            precision = round(tp / len(pred_set), 4) if pred_set else 0.0
            recall = round(tp / len(oracle_ids), 4) if oracle_ids else 0.0
            f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) > 0 else 0.0
            violation_rate_pct = round((fp / len(pred_set)) * 100.0, 2) if pred_set else 0.0
            return {
                "method": name,
                "oracle_eligible_count": len(oracle_ids),
                "predicted_count": len(pred_set),
                "true_positives": tp,
                "eligibility_violations_fp": fp,
                "missed_eligible_fn": fn,
                "precision": precision,
                "recall": recall,
                "f1_score": f1,
                "violation_rate_pct": violation_rate_pct,
            }

        # Multi-requirement Simulation non-double-counting verification
        scenario = SimulationScenario(
            name="Exp2 Multi-Req Verification",
            disaster_type="flood",
            severity="critical",
            center_latitude=EPICENTER_LAT,
            center_longitude=EPICENTER_LON,
            affected_radius_km=25.0,
            duration_hours=12,
            demand_multiplier=1.0,
            creator_id=admin.id,
        )
        db.add(scenario)
        db.flush()
        db.add_all([
            SimulationRequirement(scenario_id=scenario.id, skill_category="Medical & First Aid", skill_title="Trauma First Aid", min_proficiency="intermediate", urgency="critical", required_volunteers=40),
            SimulationRequirement(scenario_id=scenario.id, skill_category="Search & Rescue", skill_title=None, min_proficiency="intermediate", urgency="high", required_volunteers=40),
        ])
        db.commit()
        sim_res = SimulationService.run_simulation(db=db, scenario_id=scenario.id)
        assert sim_res.total_fulfilled <= sim_res.geographic.eligible_volunteer_count, "Double counting detected!"

        return [
            score_method("Naive Proximity Baseline", naive_prox_ids),
            score_method("Keyword-Skill Only Baseline", kw_ids),
            score_method("Remediated Two-Stage Engine", remediated_ids),
        ]
    finally:
        db.close()


def run_weight_sensitivity_experiment() -> List[Dict[str, Any]]:
    db = ExpSessionLocal()
    try:
        _, emg, _ = populate_synthetic_cohort(db, 1000, seed=SEED)
        m_res = match_volunteers_for_emergency(db=db, emergency=emg, radius_km=25.0, limit=200)
        candidates = m_res.matches
        if not candidates:
            return []

        weight_configs = [
            ("Production (40/25/15/20)", 40.0, 25.0, 15.0, 20.0),
            ("Proximity-Heavy (25/20/10/45)", 25.0, 20.0, 10.0, 45.0),
            ("Expertise-Heavy (35/35/20/10)", 35.0, 35.0, 20.0, 10.0),
            ("Equal-Weight (25/25/25/25)", 25.0, 25.0, 25.0, 25.0),
            ("Binary Skill+Dist (50/0/0/50)", 50.0, 0.0, 0.0, 50.0),
        ]

        rankings: Dict[str, List[int]] = {}
        for label, ws, wp, we, wd in weight_configs:
            scored = []
            for c in candidates:
                b = c.score_breakdown
                s_norm = b.skill_match / 40.0
                p_norm = b.proficiency / 25.0
                e_norm = b.experience / 15.0
                d_norm = b.proximity / 20.0
                total = round(ws * s_norm + wp * p_norm + we * e_norm + wd * d_norm, 4)
                scored.append((total, -c.distance_km, -c.volunteer_id, c.volunteer_id))
            scored.sort(reverse=True)
            rankings[label] = [x[3] for x in scored]

        prod_rank = rankings["Production (40/25/15/20)"]
        prod_top5 = set(prod_rank[:5])
        prod_top10 = set(prod_rank[:10])

        rows = []
        for label, ws, wp, we, wd in weight_configs:
            r = rankings[label]
            rows.append({
                "profile": label,
                "weights": f"{int(ws)}/{int(wp)}/{int(we)}/{int(wd)}",
                "candidates_evaluated": len(r),
                "kendall_tau_b": kendall_tau_b(prod_rank, r),
                "spearman_rho": spearman_rho(prod_rank, r),
                "top5_overlap_pct": round((len(prod_top5 & set(r[:5])) / max(1, len(prod_top5))) * 100.0, 1),
                "top10_overlap_pct": round((len(prod_top10 & set(r[:10])) / max(1, len(prod_top10))) * 100.0, 1),
            })
        return rows
    finally:
        db.close()


def run_concurrency_and_sync_experiments() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    db = ExpSessionLocal()
    try:
        admin, emg, _ = populate_synthetic_cohort(db, 500, seed=SEED)
        admin_token = create_access_token(data={"sub": str(admin.id), "role": admin.role, "email": admin.email})
        vols = db.query(User).filter(User.role == "skilled_volunteer", User.is_active.is_(True)).limit(10).all()
        vol0 = vols[0]
        vol_token = create_access_token(data={"sub": str(vol0.id), "role": vol0.role, "email": vol0.email})

        # Setup activity + requirement for sync and capacity race checks
        now = datetime.now(timezone.utc)
        act = CommunityActivity(
            title="Sync Bench Drill",
            description="Concurrency & sync bench",
            activity_type="drill",
            location_name="Sector 1",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=2),
            capacity=1,
            status="published",
            organizer_id=admin.id,
        )
        cap_emg = Emergency(
            title="Quota Race Emergency",
            description="Quota cap=2",
            category="Technical, Electrical & Mechanics",
            severity="high",
            location="Sector 1",
            latitude=EPICENTER_LAT,
            longitude=EPICENTER_LON,
            status="open",
            reporter_id=admin.id,
        )
        db.add_all([act, cap_emg])
        db.flush()
        cap_req = EmergencyRequirement(
            emergency_id=cap_emg.id,
            skill_category="Technical, Electrical & Mechanics",
            min_volunteers_needed=2,
            min_proficiency="intermediate",
            urgency="high",
        )
        db.add(cap_req)
        db.commit()
        emg_id = emg.id
        cap_emg_id = cap_emg.id
        cap_req_id = cap_req.id
        act_id = act.id
        race_vol_ids = [v.id for v in vols[:8]]
    finally:
        db.close()

    concurrency_rows: List[Dict[str, Any]] = []
    headers_admin = {"Authorization": f"Bearer {admin_token}"}
    headers_vol = {"Authorization": f"Bearer {vol_token}"}

    with TestClient(app) as client:
        for workers in [1, 4, 8, 16]:
            total_reqs = 64
            latencies: List[float] = []
            errors_5xx = 0
            success_2xx = 0

            def do_call(idx: int) -> Tuple[int, float]:
                t0 = time.perf_counter()
                if idx % 2 == 0:
                    r = client.get(f"/api/emergencies/{emg_id}/match-volunteers", headers=headers_admin)
                else:
                    r = client.post(
                        "/api/sync",
                        headers=headers_vol,
                        json={
                            "actions": [
                                {
                                    "client_action_id": f"bench-idemp-{idx % 8}",
                                    "action_type": "volunteer_availability",
                                    "payload": {"availability": "available"},
                                }
                            ]
                        },
                    )
                return r.status_code, (time.perf_counter() - t0) * 1000.0

            wall_t0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(do_call, i) for i in range(total_reqs)]
                for fut in as_completed(futs):
                    sc, ms = fut.result()
                    latencies.append(ms)
                    if 200 <= sc < 300:
                        success_2xx += 1
                    elif sc >= 500:
                        errors_5xx += 1
            wall_s = max(0.001, time.perf_counter() - wall_t0)

            concurrency_rows.append({
                "concurrency_workers": workers,
                "total_requests": total_reqs,
                "wall_time_s": round(wall_s, 3),
                "throughput_rps": round(total_reqs / wall_s, 2),
                "p50_ms": percentile(latencies, 50),
                "p95_ms": percentile(latencies, 95),
                "p99_ms": percentile(latencies, 99),
                "success_2xx": success_2xx,
                "errors_5xx": errors_5xx,
                "error_rate_pct": round((errors_5xx / total_reqs) * 100.0, 2),
            })

        # Concurrent Quota Enforcement Race (8 volunteers concurrently assigned to cap=2 req)
        def race_assign(vid: int) -> int:
            r = client.post(
                f"/api/emergencies/{cap_emg_id}/assignments",
                headers=headers_admin,
                json={"volunteer_id": vid, "requirement_id": cap_req_id},
            )
            return r.status_code

        race_statuses: List[int] = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for sc in ex.map(race_assign, race_vol_ids):
                race_statuses.append(sc)

        # Experiment 5: Sync Reliability & Deduplication Suite (100 mixed actions)
        # Fill activity capacity=1 with another user first
        db2 = ExpSessionLocal()
        try:
            other_vol = db2.query(User).filter(User.role == "skilled_volunteer", User.is_active.is_(True), User.id != race_vol_ids[0]).first()
            other_token = create_access_token(data={"sub": str(other_vol.id), "role": other_vol.role, "email": other_vol.email})
            asg_cancelled = EmergencyAssignment(emergency_id=emg_id, volunteer_id=race_vol_ids[0], status="cancelled")
            db2.add(asg_cancelled)
            db2.commit()
            cancelled_id = asg_cancelled.id
        finally:
            db2.close()

        fill_resp = client.post(
            "/api/sync",
            headers={"Authorization": f"Bearer {other_token}"},
            json={"actions": [{"client_action_id": "fill-act-1", "action_type": "community_rsvp", "payload": {"activity_id": act_id}}]},
        )
        assert fill_resp.status_code == 200 and len(fill_resp.json()["accepted"]) == 1, fill_resp.text

        sync_actions = []
        # 40 valid skill_create actions
        for k in range(40):
            sync_actions.append({
                "client_action_id": f"rel-skill-{k}",
                "action_type": "skill_create",
                "payload": {"name": f"Drill Skill {k}", "category": "Medical & Trauma Care", "proficiency": "Advanced", "experience_years": 2},
            })
        # 25 duplicate replays of rel-skill-0..24
        for k in range(25):
            sync_actions.append({
                "client_action_id": f"rel-skill-{k}",
                "action_type": "skill_create",
                "payload": {"name": f"Drill Skill {k}", "category": "Medical & Trauma Care", "proficiency": "Advanced", "experience_years": 2},
            })
        # 15 conflict actions (capacity full + cancelled assignment)
        for k in range(8):
            sync_actions.append({
                "client_action_id": f"rel-conf-rsvp-{k}",
                "action_type": "community_rsvp",
                "payload": {"activity_id": act_id},
            })
        for k in range(7):
            sync_actions.append({
                "client_action_id": f"rel-conf-asg-{k}",
                "action_type": "assignment_response",
                "payload": {"assignment_id": cancelled_id, "response": "accepted"},
            })
        # 20 rejected/unsupported actions
        for k in range(10):
            sync_actions.append({
                "client_action_id": f"rel-unsup-{k}",
                "action_type": "emergency_delete_offline",
                "payload": {"id": 1},
            })
        for k in range(10):
            sync_actions.append({
                "client_action_id": f"rel-badavail-{k}",
                "action_type": "volunteer_availability",
                "payload": {"availability": "invalid_state_xyz"},
            })

        # Submit in chunks of <= 50 actions (respecting SyncBatchRequest.actions max_length=50)
        s_accepted, s_conflicts, s_rejected = [], [], []
        for start_i in range(0, len(sync_actions), 50):
            chunk = sync_actions[start_i:start_i + 50]
            resp = client.post("/api/sync", headers=headers_vol, json={"actions": chunk})
            assert resp.status_code == 200, f"/api/sync failed: {resp.status_code} {resp.text}"
            part = resp.json()
            s_accepted.extend(part["accepted"])
            s_conflicts.extend(part["conflicts"])
            s_rejected.extend(part["rejected"])
        s_res = {"accepted": s_accepted, "conflicts": s_conflicts, "rejected": s_rejected}

    db3 = ExpSessionLocal()
    try:
        actual_skills_created = db3.query(Skill).filter(Skill.owner_id == race_vol_ids[0], Skill.title.like("Drill Skill %")).count()
        actual_assignments_on_cap = db3.query(EmergencyAssignment).filter(EmergencyAssignment.requirement_id == cap_req_id).count()
    finally:
        db3.close()

    sync_reliability = {
        "total_actions_submitted": len(sync_actions),
        "expected_accepted_including_replays": 65,
        "measured_accepted": len(s_res["accepted"]),
        "expected_conflicts": 15,
        "measured_conflicts": len(s_res["conflicts"]),
        "expected_rejected": 20,
        "measured_rejected": len(s_res["rejected"]),
        "expected_unique_skills_in_db": 40,
        "measured_unique_skills_in_db": actual_skills_created,
        "duplicate_db_writes": max(0, actual_skills_created - 40),
        "concurrent_quota_cap": 2,
        "concurrent_quota_requests": len(race_statuses),
        "concurrent_201_created": race_statuses.count(201),
        "concurrent_409_conflict": race_statuses.count(409),
        "final_assignments_on_capped_req": actual_assignments_on_cap,
    }

    return concurrency_rows, sync_reliability


def write_csv(filename: str, rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    path = RESULTS_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def collect_environment_metadata() -> Dict[str, Any]:
    total_ram_gb = None
    try:
        import ctypes
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
        total_ram_gb = round(mem.ullTotalPhys / (1024**3), 2)
    except Exception:
        pass

    return {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "database_backend": "Isolated SQLite (in-temp-file) via SQLAlchemy",
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_logical_cores": os.cpu_count(),
        "total_ram_gb": total_ram_gb,
        "python_version": sys.version.split()[0],
        "versions": {
            "fastapi": fastapi.__version__,
            "sqlalchemy": sqlalchemy.__version__,
            "pydantic": pydantic.__version__,
            "bcrypt": getattr(bcrypt, "__version__", "installed"),
        },
        "limitations": [
            "Latency benchmarks ran against isolated SQLite temp storage on a single machine rather than multi-node PostgreSQL under production network RTT.",
            "Response/dispatch metrics in SimulationService reflect modeled capacity allocation rules, not empirical human field mobilization times.",
            "Concurrency benchmark used FastAPI TestClient in-process ASGI execution via ThreadPoolExecutor.",
        ],
    }


def main() -> None:
    print("Collecting environment metadata...")
    env_meta = collect_environment_metadata()

    print("Running Experiment 1: Scalability & Latency Ablation (N=100..10000)...")
    scalability = run_scalability_experiment()
    write_csv("scalability_latency.csv", scalability)

    print("Running Experiment 2: Eligibility Correctness & Baselines (N=500)...")
    correctness = run_correctness_experiment()
    write_csv("correctness_baselines.csv", correctness)

    print("Running Experiment 3: Scoring-Weight Sensitivity (N=1000)...")
    sensitivity = run_weight_sensitivity_experiment()
    write_csv("weight_sensitivity.csv", sensitivity)

    print("Running Experiment 4 & 5: API Concurrency & Offline Sync Reliability...")
    concurrency, sync_rel = run_concurrency_and_sync_experiments()
    write_csv("api_concurrency.csv", concurrency)

    summary = {
        "environment": env_meta,
        "experiment_1_scalability": scalability,
        "experiment_2_correctness": correctness,
        "experiment_3_weight_sensitivity": sensitivity,
        "experiment_4_concurrency": concurrency,
        "experiment_5_sync_reliability": sync_rel,
    }
    with open(RESULTS_DIR / "all_experiments.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Experiments completed. Results saved to:", RESULTS_DIR)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
