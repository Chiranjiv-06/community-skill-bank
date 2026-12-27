"""
app/services/matching_service.py

Deterministic, rule-based volunteer matching engine for Community Skill Bank.
Evaluates disaster response requirements against eligible candidate pools using a two-stage pipeline:
- Stage 1: Hard eligibility (active status, availability, volunteer role, spatial radius & travel capacity,
           canonical skill/proficiency fit, and verified non-expired credentials when required).
- Stage 2: Deterministic 100-point scoring (Skill Fit: 40, Proficiency: 25, Experience: 15, Proximity: 20).
"""

from datetime import date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from app.models.models import Emergency, Skill
from app.models.emergency_requirement import EmergencyRequirement
from app.models.user import User
from app.models.volunteer_certification import VolunteerCertification
from app.schemas.schemas import (
    EmergencyMatchResponse,
    VolunteerMatchOut,
    MatchedRequirementInfo,
    ScoreBreakdown,
)
from app.services.location_service import (
    bounding_box_bounds,
    haversine_distance,
    validate_coordinates,
    DEFAULT_MAX_TRAVEL_DISTANCE_KM,
    ELIGIBLE_VOLUNTEER_ROLES,
)
from app.utils.taxonomy import (
    PROFICIENCY_TIERS,
    normalize_availability,
    normalize_category,
    normalize_proficiency,
)

GENERAL_ASSISTANCE_CATEGORY = "general emergency assistance"


def _clean(val: Optional[str]) -> str:
    """Normalize text: stripped, lowercase."""
    return val.strip().lower() if val else ""


def _has_verified_active_credential(
    certs: List[VolunteerCertification],
    skill_id: Optional[int],
    today: date,
) -> bool:
    """
    Check whether the candidate holds at least one non-expired, verified credential.
    If skill_id is specified, matches credentials linked to that skill OR general unlinked credentials.
    """
    for cert in certs:
        if cert.verification_status != "verified":
            continue
        if cert.expiry_date is not None and cert.expiry_date < today:
            continue
        if skill_id is None or cert.skill_id is None or cert.skill_id == skill_id:
            return True
    return False


def match_volunteers_for_emergency(
    db: Session,
    emergency: Emergency,
    radius_km: float = 20.0,
    min_score: float = 0.0,
    limit: int = 50,
) -> EmergencyMatchResponse:
    """
    Two-stage rule-based matching engine:
    Stage 1: Hard capability, role, availability, coordinate, travel radius, and credential filtering.
    Stage 2: Deterministic 100-point scoring on qualified candidates (Skill: 40, Prof: 25, Exp: 15, Prox: 20).
    """
    if not validate_coordinates(emergency.latitude, emergency.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Emergency location is not available",
        )

    requirements: List[EmergencyRequirement] = emergency.requirements
    total_reqs = len(requirements)

    if total_reqs == 0:
        return EmergencyMatchResponse(
            emergency_id=emergency.id,
            emergency_title=emergency.title,
            radius_km=radius_km,
            total_requirements=0,
            total_matches=0,
            message="No emergency requirements defined for this incident. Use /nearby-volunteers for general proximity discovery.",
            matches=[],
        )

    min_lat, max_lat, min_lon, max_lon = bounding_box_bounds(
        emergency.latitude, emergency.longitude, radius_km
    )

    # Single eager-loaded spatial-bounded query (prevents N+1 skill/profile/cert queries)
    candidates = (
        db.query(User)
        .options(
            joinedload(User.skills),
            joinedload(User.volunteer_profile),
            joinedload(User.certifications_structured),
        )
        .filter(
            User.role.in_(ELIGIBLE_VOLUNTEER_ROLES),
            User.is_active.is_(True),
            User.latitude.isnot(None),
            User.longitude.isnot(None),
            User.latitude >= min_lat,
            User.latitude <= max_lat,
            User.longitude >= min_lon,
            User.longitude <= max_lon,
        )
        .all()
    )

    today = date.today()
    matched_volunteers: List[VolunteerMatchOut] = []

    for cand in candidates:
        # -------------------------------------------------------------
        # STAGE 1: HARD ELIGIBILITY FILTERING
        # -------------------------------------------------------------
        if not validate_coordinates(cand.latitude, cand.longitude):
            continue

        # Exclude explicitly unavailable or busy responders
        if normalize_availability(cand.availability) in ("unavailable", "busy"):
            continue

        distance = haversine_distance(
            emergency.latitude,
            emergency.longitude,
            cand.latitude,
            cand.longitude,
        )

        if distance > radius_km:
            continue

        profile = cand.volunteer_profile
        max_travel = DEFAULT_MAX_TRAVEL_DISTANCE_KM
        if profile is not None and profile.max_travel_distance_km is not None and profile.max_travel_distance_km > 0:
            max_travel = profile.max_travel_distance_km

        if distance > max_travel:
            continue

        satisfied_reqs: List[MatchedRequirementInfo] = []
        req_evaluations: List[Dict[str, Any]] = []

        cand_skills: List[Skill] = cand.skills or []
        cand_certs: List[VolunteerCertification] = cand.certifications_structured or []

        for req in requirements:
            req_cat_canonical = normalize_category(req.skill_category)
            req_cat_norm = _clean(req_cat_canonical)
            req_title_norm = _clean(req.skill_title)
            req_tier = PROFICIENCY_TIERS.get(normalize_proficiency(req.min_proficiency), 2)
            requires_verification = bool(getattr(req, "requires_verification", False))

            best_skill_for_req: Optional[Skill] = None
            best_rank_tuple = (0, -1)  # (proficiency_tier, experience_years)

            # A. Check registered skills using canonicalized categories
            for skill in cand_skills:
                skill_cat_norm = _clean(normalize_category(skill.category))
                skill_title_norm = _clean(skill.title)
                skill_tier = PROFICIENCY_TIERS.get(normalize_proficiency(skill.proficiency), 2)
                skill_exp = max(0, skill.experience_years or 0)

                if skill_cat_norm != req_cat_norm:
                    continue

                if req_title_norm and skill_title_norm != req_title_norm:
                    continue

                if skill_tier < req_tier:
                    continue

                # Credential check if requirement mandates verified non-expired credentials
                if requires_verification and not _has_verified_active_credential(cand_certs, skill.id, today):
                    continue

                rank_tuple = (skill_tier, skill_exp)
                if rank_tuple > best_rank_tuple:
                    best_rank_tuple = rank_tuple
                    best_skill_for_req = skill

            # B. Safe general-assistance exception for non-credential-gated generic requests
            is_generic_assistance = (req_cat_norm == GENERAL_ASSISTANCE_CATEGORY)
            matched_via_citizen_generic = False

            if not best_skill_for_req and is_generic_assistance and not requires_verification:
                matched_via_citizen_generic = True

            if best_skill_for_req or matched_via_citizen_generic:
                # -------------------------------------------------------------
                # STAGE 2: 100-POINT SCORING
                # -------------------------------------------------------------
                if best_skill_for_req:
                    matched_title = best_skill_for_req.title
                    matched_prof_str = normalize_proficiency(best_skill_for_req.proficiency)
                    cand_tier = PROFICIENCY_TIERS.get(matched_prof_str, 2)
                    cand_exp = max(0, best_skill_for_req.experience_years or 0)

                    # 1. Skill Fit (Max 40 pts)
                    skill_fit_score = 40.0

                    # 2. Proficiency (Max 25 pts)
                    prof_score = min(25.0, 15.0 + max(0.0, 5.0 * (cand_tier - req_tier)))

                    # 3. Experience (Max 15 pts)
                    exp_score = min(15.0, round(1.5 * min(10, cand_exp), 2))

                else:
                    # Baseline for unspecialized general emergency assistance
                    matched_title = "General Volunteer Support"
                    matched_prof_str = "intermediate"
                    cand_exp = 0
                    skill_fit_score = 30.0
                    prof_score = 15.0
                    exp_score = 0.0

                # 4. Proximity (Max 20 pts)
                proximity_score = min(20.0, round(20.0 * max(0.0, 1.0 - (distance / radius_km)), 2))

                total_req_score = min(100.0, round(skill_fit_score + prof_score + exp_score + proximity_score, 2))

                satisfied_reqs.append(
                    MatchedRequirementInfo(
                        requirement_id=req.id,
                        skill_category=req_cat_canonical,
                        matched_skill_title=matched_title,
                        proficiency=matched_prof_str,
                        experience_years=cand_exp,
                    )
                )

                req_evaluations.append({
                    "score": total_req_score,
                    "breakdown": ScoreBreakdown(
                        skill_match=skill_fit_score,
                        proficiency=prof_score,
                        experience=exp_score,
                        proximity=proximity_score,
                    ),
                })

        if satisfied_reqs and req_evaluations:
            # Highest valid requirement score as primary ranking score (never sum scores)
            best_eval = max(req_evaluations, key=lambda x: x["score"])
            primary_score = best_eval["score"]
            primary_breakdown = best_eval["breakdown"]

            if primary_score >= min_score:
                matched_volunteers.append(
                    VolunteerMatchOut(
                        volunteer_id=cand.id,
                        full_name=cand.full_name,
                        email=cand.email,
                        phone=cand.phone,
                        role=cand.role,
                        location=cand.location,
                        distance_km=round(distance, 2),
                        match_score=primary_score,
                        matched_requirements=satisfied_reqs,
                        score_breakdown=primary_breakdown,
                    )
                )

    matched_volunteers.sort(key=lambda v: (-v.match_score, v.distance_km))

    final_matches = matched_volunteers[:limit]

    return EmergencyMatchResponse(
        emergency_id=emergency.id,
        emergency_title=emergency.title,
        radius_km=radius_km,
        total_requirements=total_reqs,
        total_matches=len(matched_volunteers),
        message=None,
        matches=final_matches,
    )
