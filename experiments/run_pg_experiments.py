"""
experiments/run_pg_experiments.py

Reproducible Experimental Evaluation Suite against an ISOLATED PostgreSQL 17 test database
(`community_skill_bank_bench`, strictly never touching `community_skill_bank`).
Also includes an independent raw-SQL oracle ground-truth validator and live TCP Uvicorn
concurrency & synchronization benchmarks, plus anonymized synthetic dataset export.

Run with:
    d:/community-skill-bank/venv/Scripts/python.exe experiments/run_pg_experiments.py
"""

import csv
import json
import math
import os
import platform
import random
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import bcrypt
import fastapi
import httpx
import pydantic
import sqlalchemy
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import joinedload, sessionmaker

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
RESULTS_DIR = REPO_ROOT / "experiments" / "results"
DATA_DIR = REPO_ROOT / "experiments" / "data"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(REPO_ROOT / ".env")
_RAW_DB_URL = os.environ["DATABASE_URL"]
PG_BENCH_URL = urllib.parse.urlparse(_RAW_DB_URL)._replace(path="/community_skill_bank_bench").geturl()

# Point runtime environment strictly to isolated benchmark PostgreSQL DB
os.environ["DATABASE_URL"] = PG_BENCH_URL
os.environ["SECRET_KEY"] = "pg-bench-isolated-secret-key-minimum-32-chars-ok"
os.environ["ENVIRONMENT"] = "test"
os.environ["DISABLE_RATE_LIMIT"] = "true"

from app.database.base import Base  # noqa: E402
from app.database.init_db import initialize_database  # noqa: E402
from app.models.community_activity import CommunityActivity  # noqa: E402
from app.models.emergency_assignment import EmergencyAssignment  # noqa: E402
from app.models.emergency_requirement import EmergencyRequirement  # noqa: E402
from app.models.models import Emergency, Skill  # noqa: E402
from app.models.simulation import SimulationRequirement, SimulationScenario  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.volunteer_certification import VolunteerCertification  # noqa: E402
from app.models.volunteer_profile import VolunteerProfile  # noqa: E402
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
    normalize_availability,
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

pg_engine = create_engine(PG_BENCH_URL, pool_size=24, max_overflow=16)
PgSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=pg_engine)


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
    pos_b = {vid: idx for idx, vid in enumerate(rank_b)}
    n = len(rank_a)
    if n < 2:
        return 1.0
    concordant = 0
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            if pos_b[rank_a[i]] < pos_b[rank_a[j]]:
                concordant += 1
            else:
                discordant += 1
    return round((concordant - discordant) / (n * (n - 1) / 2), 4)


def spearman_rho(rank_a: List[int], rank_b: List[int]) -> float:
    n = len(rank_a)
    if n < 2:
        return 1.0
    pos_a = {vid: idx for idx, vid in enumerate(rank_a)}
    pos_b = {vid: idx for idx, vid in enumerate(rank_b)}
    d2 = sum((pos_a[vid] - pos_b[vid]) ** 2 for vid in rank_a)
    return round(1.0 - (6.0 * d2) / (n * (n**2 - 1)), 4)


def reset_and_populate_pg(db, n_volunteers: int, seed: int = SEED, export_dataset: bool = False) -> Tuple[User, Emergency, Dict[str, Any]]:
    """Reset isolated benchmark database and populate deterministic synthetic data."""
    db.close()
    Base.metadata.drop_all(bind=pg_engine)
    initialize_database(target_engine=pg_engine)

    s = PgSessionLocal()
    try:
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
        s.add(admin)
        s.flush()

        stats = {"active": 0, "available": 0, "busy": 0, "unavailable": 0, "verified_certs": 0}
        today = date.today()
        proficiencies = ["beginner", "intermediate", "advanced", "expert"]
        prof_weights = [0.15, 0.40, 0.30, 0.15]

        users_batch: List[User] = []
        exported_users: List[Dict[str, Any]] = []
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

            lat = max(-89.9, min(89.9, EPICENTER_LAT + rng.gauss(0.0, 0.18)))
            lon = max(-179.9, min(179.9, EPICENTER_LON + rng.gauss(0.0, 0.18)))

            if is_active:
                stats["active"] += 1
            stats[avail] += 1

            u = User(
                full_name=f"Synthetic Responder {i+1:05d}",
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

        s.add_all(users_batch)
        s.flush()

        profiles_batch: List[VolunteerProfile] = []
        skills_batch: List[Skill] = []
        for idx, u in enumerate(users_batch):
            max_travel = rng.choice([10.0, 20.0, 35.0, 50.0, 75.0])
            profiles_batch.append(VolunteerProfile(user_id=u.id, max_travel_distance_km=max_travel))
            u_skills_meta = []

            if u.role == "skilled_volunteer":
                n_skills = rng.choice([1, 2, 2, 3])
                chosen_cats = rng.sample(list(CANONICAL_SKILL_CATEGORIES[:-1]), k=n_skills)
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
                    u_skills_meta.append(f"{cat}:{title}:{prof}:{exp_yrs}")

            if export_dataset:
                exported_users.append({
                    "synthetic_id": u.id,
                    "role": u.role,
                    "is_active": u.is_active,
                    "availability": u.availability,
                    "sector": u.location,
                    "latitude": u.latitude,
                    "longitude": u.longitude,
                    "max_travel_distance_km": max_travel,
                    "skills": "|".join(u_skills_meta),
                })

        s.add_all(profiles_batch)
        s.add_all(skills_batch)
        s.flush()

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

        s.add_all(certs_batch)

        emg = Emergency(
            title="PostgreSQL Benchmark Trauma Incident",
            description="Synthetic benchmark emergency on PostgreSQL",
            category="Medical & First Aid",
            severity="critical",
            location="Sector 1 Crossing",
            latitude=EPICENTER_LAT,
            longitude=EPICENTER_LON,
            status="open",
            reporter_id=admin.id,
        )
        s.add(emg)
        s.flush()
        s.add(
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
        s.commit()
        s.refresh(emg)
        s.refresh(admin)

        if export_dataset:
            csv_path = DATA_DIR / f"synthetic_volunteers_{n_volunteers}.csv"
            with open(csv_path, "w", newline="", encoding="utf-8") as cf:
                w = csv.DictWriter(cf, fieldnames=list(exported_users[0].keys()))
                w.writeheader()
                w.writerows(exported_users)
            json_path = DATA_DIR / f"synthetic_cohort_{n_volunteers}.json"
            json_path.write_text(
                json.dumps({
                    "seed": seed,
                    "n_volunteers": n_volunteers,
                    "epicenter": [EPICENTER_LAT, EPICENTER_LON],
                    "cohort_stats": stats,
                    "anonymized_synthetic_volunteers": exported_users,
                }, indent=2),
                encoding="utf-8",
            )

        return admin, emg, stats
    finally:
        s.close()


def baseline_full_table_scan_match(db, emergency: Emergency, radius_km: float = 25.0) -> Tuple[int, int]:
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
        if any(s.category == "Medical & First Aid" and s.title == "Trauma First Aid" for s in cand.skills):
            qualified += 1
    return len(candidates), qualified


def run_scalability_pg() -> List[Dict[str, Any]]:
    scales = [100, 500, 1000, 5000, 10000]
    trials = 11
    warmup = 2
    rows: List[Dict[str, Any]] = []

    for n in scales:
        db = PgSessionLocal()
        try:
            _admin, emg, stats = reset_and_populate_pg(db, n, seed=SEED, export_dataset=(n == 500))
            db = PgSessionLocal()
            emg = db.query(Emergency).options(joinedload(Emergency.requirements)).filter(Emergency.id == emg.id).first()

            for _ in range(warmup):
                db.expire_all()
                baseline_full_table_scan_match(db, emg, radius_km=25.0)
                db.expire_all()
                match_volunteers_for_emergency(db=db, emergency=emg, radius_km=25.0, limit=50)
                db.expire_all()
                generate_volunteer_recommendations(db=db, emergency=emg, radius_km=25.0, limit=50)

            base_lat, opt_lat, rec_lat = [], [], []
            scanned, matches_cnt, recs_cnt = 0, 0, 0

            for _ in range(trials):
                db.expire_all()
                t0 = time.perf_counter()
                scanned, _ = baseline_full_table_scan_match(db, emg, radius_km=25.0)
                base_lat.append((time.perf_counter() - t0) * 1000.0)

                db.expire_all()
                t1 = time.perf_counter()
                m_res = match_volunteers_for_emergency(db=db, emergency=emg, radius_km=25.0, limit=50)
                opt_lat.append((time.perf_counter() - t1) * 1000.0)
                matches_cnt = m_res.total_matches

                db.expire_all()
                t2 = time.perf_counter()
                r_res = generate_volunteer_recommendations(db=db, emergency=emg, radius_km=25.0, limit=50)
                rec_lat.append((time.perf_counter() - t2) * 1000.0)
                recs_cnt = r_res.total_recommendations

            base_p50 = percentile(base_lat, 50)
            opt_p50 = percentile(opt_lat, 50)
            rows.append({
                "n_volunteers": n,
                "active_volunteers": stats["active"],
                "baseline_scanned": scanned,
                "matched_returned": matches_cnt,
                "recommendations_returned": recs_cnt,
                "baseline_p50_ms": base_p50,
                "baseline_p95_ms": percentile(base_lat, 95),
                "baseline_p99_ms": percentile(base_lat, 99),
                "optimized_p50_ms": opt_p50,
                "optimized_p95_ms": percentile(opt_lat, 95),
                "optimized_p99_ms": percentile(opt_lat, 99),
                "recommendation_p50_ms": percentile(rec_lat, 50),
                "recommendation_p95_ms": percentile(rec_lat, 95),
                "recommendation_p99_ms": percentile(rec_lat, 99),
                "speedup_factor": round(base_p50 / max(0.001, opt_p50), 2),
            })
        finally:
            db.close()

    return rows


def run_correctness_and_independent_validation_pg() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    db = PgSessionLocal()
    try:
        admin, emg, _ = reset_and_populate_pg(db, 500, seed=SEED)
        db = PgSessionLocal()
        emg = db.query(Emergency).options(joinedload(Emergency.requirements)).filter(Emergency.id == emg.id).first()
        admin = db.query(User).filter(User.id == admin.id).first()
        radius_km = 20.0

        # Independent Pure-SQL Oracle Ground-Truth Query (does not import matching_service/taxonomy)
        sql_oracle = text("""
            SELECT DISTINCT u.id
            FROM users u
            JOIN skills s ON s.owner_id = u.id
            LEFT JOIN volunteer_profiles vp ON vp.user_id = u.id
            JOIN volunteer_certifications vc ON vc.user_id = u.id
            WHERE u.role IN ('skilled_volunteer', 'citizen_volunteer', 'volunteer')
              AND u.is_active = TRUE
              AND LOWER(TRIM(COALESCE(u.availability, 'available'))) = 'available'
              AND u.latitude BETWEEN -90 AND 90
              AND u.longitude BETWEEN -180 AND 180
              AND (
                6371.0 * 2.0 * ASIN(SQRT(
                    POWER(SIN(RADIANS(u.latitude - :elat) / 2.0), 2)
                    + COS(RADIANS(:elat)) * COS(RADIANS(u.latitude))
                    * POWER(SIN(RADIANS(u.longitude - :elon) / 2.0), 2)
                ))
              ) <= LEAST(:rad, COALESCE(NULLIF(vp.max_travel_distance_km, 0), 50.0))
              AND LOWER(TRIM(s.category)) = 'medical & first aid'
              AND LOWER(TRIM(s.title)) = 'trauma first aid'
              AND LOWER(TRIM(s.proficiency)) IN ('intermediate', 'advanced', 'expert')
              AND vc.verification_status = 'verified'
              AND (vc.expiry_date IS NULL OR vc.expiry_date >= CURRENT_DATE)
              AND (vc.skill_id IS NULL OR vc.skill_id = s.id)
        """)
        oracle_ids = {r[0] for r in db.execute(sql_oracle, {"elat": EPICENTER_LAT, "elon": EPICENTER_LON, "rad": radius_km}).fetchall()}

        # Independent Python all-rows load for Naive & Keyword baselines
        all_vols = db.query(User).options(joinedload(User.skills), joinedload(User.volunteer_profile)).filter(User.role.in_(ELIGIBLE_VOLUNTEER_ROLES)).all()

        prox_candidates = []
        for v in all_vols:
            if validate_coordinates(v.latitude, v.longitude):
                d = haversine_distance(emg.latitude, emg.longitude, v.latitude, v.longitude)
                if d <= radius_km:
                    prox_candidates.append((d, v.id))
        prox_candidates.sort()
        naive_prox_ids = [vid for _, vid in prox_candidates[:max(len(oracle_ids), 20)]]

        kw_ids = [
            v.id for v in all_vols
            if any(sk.category == "Medical & First Aid" and sk.title == "Trauma First Aid" for sk in v.skills)
        ]

        m_res = match_volunteers_for_emergency(db=db, emergency=emg, radius_km=radius_km, limit=500)
        remediated_ids = [m.volunteer_id for m in m_res.matches]

        # Independent assertion: PostgreSQL SQL oracle set == Remediated Python engine set
        oracle_parity = (set(remediated_ids) == oracle_ids)

        def score_method(name: str, predicted_ids: List[int]) -> Dict[str, Any]:
            pred_set = set(predicted_ids)
            tp = len(pred_set & oracle_ids)
            fp = len(pred_set - oracle_ids)
            fn = len(oracle_ids - pred_set)
            precision = round(tp / len(pred_set), 4) if pred_set else 0.0
            recall = round(tp / len(oracle_ids), 4) if oracle_ids else 0.0
            f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) > 0 else 0.0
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
                "violation_rate_pct": round((fp / len(pred_set)) * 100.0, 2) if pred_set else 0.0,
            }

        # Simulation non-double-counting check on PostgreSQL
        scenario = SimulationScenario(
            name="PG Multi-Req Non-Double-Counting",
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
        sim_non_double_count = sim_res.total_fulfilled <= sim_res.geographic.eligible_volunteer_count

        validation_meta = {
            "independent_sql_oracle_count": len(oracle_ids),
            "remediated_engine_count": len(set(remediated_ids)),
            "exact_oracle_parity": oracle_parity,
            "simulation_fulfilled": sim_res.total_fulfilled,
            "simulation_eligible_pool": sim_res.geographic.eligible_volunteer_count,
            "simulation_non_double_count_verified": sim_non_double_count,
        }

        return [
            score_method("Naive Proximity Baseline (top-20)", naive_prox_ids),
            score_method("Keyword-Skill Only Baseline", kw_ids),
            score_method("Remediated Two-Stage Engine", remediated_ids),
        ], validation_meta
    finally:
        db.close()


def run_weight_sensitivity_pg() -> List[Dict[str, Any]]:
    db = PgSessionLocal()
    try:
        _, emg, _ = reset_and_populate_pg(db, 1000, seed=SEED)
        db = PgSessionLocal()
        emg = db.query(Emergency).options(joinedload(Emergency.requirements)).filter(Emergency.id == emg.id).first()
        candidates = match_volunteers_for_emergency(db=db, emergency=emg, radius_km=25.0, limit=200).matches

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
                total = round(ws * (b.skill_match / 40.0) + wp * (b.proficiency / 25.0) + we * (b.experience / 15.0) + wd * (b.proximity / 20.0), 4)
                scored.append((total, -c.distance_km, -c.volunteer_id, c.volunteer_id))
            scored.sort(reverse=True)
            rankings[label] = [x[3] for x in scored]

        prod_rank = rankings["Production (40/25/15/20)"]
        prod_top5, prod_top10 = set(prod_rank[:5]), set(prod_rank[:10])
        return [
            {
                "profile": label,
                "weights": f"{int(ws)}/{int(wp)}/{int(we)}/{int(wd)}",
                "candidates_evaluated": len(rankings[label]),
                "kendall_tau_b": kendall_tau_b(prod_rank, rankings[label]),
                "spearman_rho": spearman_rho(prod_rank, rankings[label]),
                "top5_overlap_pct": round((len(prod_top5 & set(rankings[label][:5])) / max(1, len(prod_top5))) * 100.0, 1),
                "top10_overlap_pct": round((len(prod_top10 & set(rankings[label][:10])) / max(1, len(prod_top10))) * 100.0, 1),
            }
            for label, ws, wp, we, wd in weight_configs
        ]
    finally:
        db.close()


def run_live_tcp_concurrency_and_sync_pg() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    db = PgSessionLocal()
    try:
        admin, emg, _ = reset_and_populate_pg(db, 500, seed=SEED)
        db = PgSessionLocal()
        admin = db.query(User).filter(User.id == admin.id).first()
        emg = db.query(Emergency).filter(Emergency.id == emg.id).first()
        vols = db.query(User).filter(User.role == "skilled_volunteer", User.is_active.is_(True)).limit(10).all()
        vol0, other_vol = vols[0], vols[1]

        now = datetime.now(timezone.utc)
        act = CommunityActivity(
            title="PG Sync Bench Drill",
            description="PostgreSQL concurrency & sync bench",
            activity_type="drill",
            location_name="Sector 1",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=2),
            capacity=1,
            status="published",
            organizer_id=admin.id,
        )
        cap_emg = Emergency(
            title="PG Quota Race Emergency",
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
        asg_cancelled = EmergencyAssignment(emergency_id=emg.id, volunteer_id=vol0.id, status="cancelled")
        db.add_all([cap_req, asg_cancelled])
        db.commit()

        admin_tok = create_access_token(data={"sub": str(admin.id), "role": admin.role, "email": admin.email})
        vol_tok = create_access_token(data={"sub": str(vol0.id), "role": vol0.role, "email": vol0.email})
        other_tok = create_access_token(data={"sub": str(other_vol.id), "role": other_vol.role, "email": other_vol.email})

        emg_id, cap_emg_id, cap_req_id, act_id, cancelled_id = emg.id, cap_emg.id, cap_req.id, act.id, asg_cancelled.id
        race_vol_ids = [v.id for v in vols[:8]]
    finally:
        db.close()

    port = 8013
    base_http = f"http://127.0.0.1:{port}"
    srv_env = os.environ.copy()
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
        env=srv_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        for _ in range(40):
            try:
                if httpx.get(f"{base_http}/health", timeout=1.0).status_code == 200:
                    break
            except Exception:
                pass
            time.sleep(0.25)

        h_adm = {"Authorization": f"Bearer {admin_tok}"}
        h_vol = {"Authorization": f"Bearer {vol_tok}"}
        h_oth = {"Authorization": f"Bearer {other_tok}"}

        concurrency_rows = []
        for workers in [1, 4, 8, 16]:
            total_reqs = 64
            latencies: List[float] = []
            errors_5xx = 0
            success_2xx = 0

            def call_api(idx: int) -> Tuple[int, float]:
                t0 = time.perf_counter()
                with httpx.Client(base_url=base_http, timeout=15.0) as c:
                    if idx % 2 == 0:
                        r = c.get(f"/api/emergencies/{emg_id}/match-volunteers", headers=h_adm)
                    else:
                        r = c.post(
                            "/api/sync",
                            headers=h_vol,
                            json={"actions": [{"client_action_id": f"pg-idemp-{idx % 8}", "action_type": "volunteer_availability", "payload": {"availability": "available"}}]},
                        )
                return r.status_code, (time.perf_counter() - t0) * 1000.0

            wt0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as ex:
                for sc, ms in ex.map(call_api, range(total_reqs)):
                    latencies.append(ms)
                    if 200 <= sc < 300:
                        success_2xx += 1
                    elif sc >= 500:
                        errors_5xx += 1
            wall_s = max(0.001, time.perf_counter() - wt0)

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

        # Concurrent PostgreSQL Quota Race (SELECT ... FOR UPDATE)
        def race_assign(vid: int) -> int:
            with httpx.Client(base_url=base_http, timeout=15.0) as c:
                return c.post(f"/api/emergencies/{cap_emg_id}/assignments", headers=h_adm, json={"volunteer_id": vid, "requirement_id": cap_req_id}).status_code

        with ThreadPoolExecutor(max_workers=8) as ex:
            race_statuses = list(ex.map(race_assign, race_vol_ids))

        # Experiment 5: Sync Reliability over live TCP HTTP + PostgreSQL
        with httpx.Client(base_url=base_http, timeout=15.0) as c:
            fill_r = c.post("/api/sync", headers=h_oth, json={"actions": [{"client_action_id": "pg-fill-1", "action_type": "community_rsvp", "payload": {"activity_id": act_id}}]})
            assert fill_r.status_code == 200 and len(fill_r.json()["accepted"]) == 1, fill_r.text

            sync_actions = (
                [{"client_action_id": f"pg-sk-{k}", "action_type": "skill_create", "payload": {"name": f"PG Skill {k}", "category": "Medical & Trauma Care", "proficiency": "Advanced", "experience_years": 2}} for k in range(40)]
                + [{"client_action_id": f"pg-sk-{k}", "action_type": "skill_create", "payload": {"name": f"PG Skill {k}", "category": "Medical & Trauma Care", "proficiency": "Advanced", "experience_years": 2}} for k in range(25)]
                + [{"client_action_id": f"pg-cf-rsvp-{k}", "action_type": "community_rsvp", "payload": {"activity_id": act_id}} for k in range(8)]
                + [{"client_action_id": f"pg-cf-asg-{k}", "action_type": "assignment_response", "payload": {"assignment_id": cancelled_id, "response": "accepted"}} for k in range(7)]
                + [{"client_action_id": f"pg-uns-{k}", "action_type": "unsupported_op", "payload": {}} for k in range(10)]
                + [{"client_action_id": f"pg-bad-{k}", "action_type": "volunteer_availability", "payload": {"availability": "bad_val"}} for k in range(10)]
            )
            acc, conf, rej = [], [], []
            for start_i in range(0, len(sync_actions), 50):
                resp = c.post("/api/sync", headers=h_vol, json={"actions": sync_actions[start_i:start_i + 50]})
                assert resp.status_code == 200, resp.text
                part = resp.json()
                acc.extend(part["accepted"])
                conf.extend(part["conflicts"])
                rej.extend(part["rejected"])

        db2 = PgSessionLocal()
        try:
            sk_cnt = db2.query(Skill).filter(Skill.owner_id == race_vol_ids[0], Skill.title.like("PG Skill %")).count()
            cap_cnt = db2.query(EmergencyAssignment).filter(EmergencyAssignment.requirement_id == cap_req_id).count()
        finally:
            db2.close()

        sync_rel = {
            "total_actions_submitted": len(sync_actions),
            "measured_accepted": len(acc),
            "measured_conflicts": len(conf),
            "measured_rejected": len(rej),
            "unique_skills_in_pg_db": sk_cnt,
            "duplicate_db_writes": max(0, sk_cnt - 40),
            "concurrent_quota_cap": 2,
            "concurrent_quota_requests": len(race_statuses),
            "concurrent_201_created": race_statuses.count(201),
            "concurrent_409_conflict": race_statuses.count(409),
            "final_assignments_on_capped_req": cap_cnt,
        }
        return concurrency_rows, sync_rel
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def write_csv(filename: str, rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    with open(RESULTS_DIR / filename, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    pg_ver = ""
    with pg_engine.connect() as conn:
        pg_ver = conn.execute(text("SELECT version();")).scalar()

    env_meta = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "database_backend": "Isolated PostgreSQL 17.9 (community_skill_bank_bench) via SQLAlchemy + psycopg2",
        "postgresql_version": pg_ver,
        "os": platform.platform(),
        "cpu_logical_cores": os.cpu_count(),
        "python_version": sys.version.split()[0],
        "versions": {
            "fastapi": fastapi.__version__,
            "sqlalchemy": sqlalchemy.__version__,
            "pydantic": pydantic.__version__,
            "bcrypt": getattr(bcrypt, "__version__", "installed"),
        },
    }

    print("Running PostgreSQL Experiment 1: Scalability (N=100..10000) + exporting synthetic N=500 dataset...")
    scalability = run_scalability_pg()
    write_csv("pg_scalability_latency.csv", scalability)

    print("Running PostgreSQL Experiment 2: Correctness & Independent SQL Oracle Validation...")
    correctness, validation_meta = run_correctness_and_independent_validation_pg()
    write_csv("pg_correctness_baselines.csv", correctness)

    print("Running PostgreSQL Experiment 3: Weight Sensitivity (N=1000)...")
    sensitivity = run_weight_sensitivity_pg()
    write_csv("pg_weight_sensitivity.csv", sensitivity)

    print("Running PostgreSQL Experiment 4 & 5: Live TCP Uvicorn Concurrency & Sync Reliability...")
    concurrency, sync_rel = run_live_tcp_concurrency_and_sync_pg()
    write_csv("pg_api_concurrency.csv", concurrency)

    summary = {
        "environment": env_meta,
        "experiment_1_pg_scalability": scalability,
        "experiment_2_pg_correctness": correctness,
        "experiment_2_independent_sql_validation": validation_meta,
        "experiment_3_pg_weight_sensitivity": sensitivity,
        "experiment_4_pg_tcp_concurrency": concurrency,
        "experiment_5_pg_sync_reliability": sync_rel,
    }
    (RESULTS_DIR / "pg_all_experiments.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("PG_BENCH_SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
