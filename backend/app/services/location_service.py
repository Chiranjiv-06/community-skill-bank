"""
app/services/location_service.py

Spatial calculation, coordinate validation, bounding-box pre-filtering,
and volunteer proximity services for Community Skill Bank.
"""

import math
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from app.models.models import Emergency
from app.models.user import User
from app.utils.taxonomy import normalize_availability

# Earth radius constant in kilometers (mean Earth radius)
EARTH_RADIUS_KM: float = 6371.0

# Platform default volunteer travel radius in km if not specified in VolunteerProfile
DEFAULT_MAX_TRAVEL_DISTANCE_KM: float = 20.0

# Allowed volunteer roles for spatial dispatch
ELIGIBLE_VOLUNTEER_ROLES = {"skilled_volunteer", "citizen_volunteer", "volunteer"}


def validate_coordinates(latitude: Optional[float], longitude: Optional[float]) -> bool:
    """
    Validate that latitude and longitude coordinates are within valid geographic ranges:
    - Latitude:  -90.0 to +90.0 degrees
    - Longitude: -180.0 to +180.0 degrees
    """
    if latitude is None or longitude is None:
        return False
    if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
        return False
    if math.isnan(latitude) or math.isnan(longitude):
        return False
    return (-90.0 <= latitude <= 90.0) and (-180.0 <= longitude <= 180.0)


def bounding_box_bounds(
    latitude: float, longitude: float, radius_km: float
) -> Tuple[float, float, float, float]:
    """
    Compute a conservative rectangular lat/lon bounding box (with 1% safety margin)
    that is strictly a superset of the great-circle disk of radius_km.
    Returns (min_lat, max_lat, min_lon, max_lon).
    """
    safe_radius = max(0.1, radius_km * 1.01)
    delta_lat = safe_radius / 111.0
    min_lat = max(-90.0, latitude - delta_lat)
    max_lat = min(90.0, latitude + delta_lat)

    # Near poles or across antimeridian, fall back to full longitude span
    if abs(latitude) >= 89.0:
        return (min_lat, max_lat, -180.0, 180.0)

    cos_lat = max(0.01, math.cos(math.radians(latitude)))
    delta_lon = safe_radius / (111.0 * cos_lat)
    if longitude - delta_lon < -180.0 or longitude + delta_lon > 180.0 or delta_lon >= 180.0:
        return (min_lat, max_lat, -180.0, 180.0)

    return (min_lat, max_lat, longitude - delta_lon, longitude + delta_lon)


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on the Earth surface using the Haversine formula.
    Returns distance in kilometers.
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
    )
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return EARTH_RADIUS_KM * c


def get_nearby_eligible_volunteers(
    db: Session,
    emergency: Emergency,
    radius_km: float = 20.0,
) -> List[Dict[str, Any]]:
    """
    Query, filter, and rank nearby eligible volunteers for a given emergency incident.

    Eligibility criteria:
    1. Active user (`is_active = True`)
    2. Available status (normalized availability not in {'unavailable', 'busy'})
    3. Role is one of `skilled_volunteer`, `citizen_volunteer`, or legacy `volunteer` (admin excluded)
    4. Valid coordinates on user record within SQL bounding box
    5. Exact Haversine distance <= min(radius_km, volunteer.max_travel_distance_km)

    Returns a list of dicts ordered by distance ascending.
    """
    if not validate_coordinates(emergency.latitude, emergency.longitude):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Emergency location is not available",
        )

    min_lat, max_lat, min_lon, max_lon = bounding_box_bounds(
        emergency.latitude, emergency.longitude, radius_km
    )

    volunteers = (
        db.query(User)
        .options(joinedload(User.volunteer_profile))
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

    eligible_nearby = []

    for volunteer in volunteers:
        if not validate_coordinates(volunteer.latitude, volunteer.longitude):
            continue

        if normalize_availability(volunteer.availability) in ("unavailable", "busy"):
            continue

        distance = haversine_distance(
            emergency.latitude,
            emergency.longitude,
            volunteer.latitude,
            volunteer.longitude,
        )

        if distance > radius_km:
            continue

        profile = volunteer.volunteer_profile
        max_travel = DEFAULT_MAX_TRAVEL_DISTANCE_KM
        if profile is not None and profile.max_travel_distance_km is not None and profile.max_travel_distance_km > 0:
            max_travel = profile.max_travel_distance_km

        if distance > max_travel:
            continue

        eligible_nearby.append({
            "id": volunteer.id,
            "full_name": volunteer.full_name,
            "email": volunteer.email,
            "phone": volunteer.phone,
            "role": volunteer.role,
            "location": volunteer.location,
            "availability": normalize_availability(volunteer.availability),
            "distance_km": round(distance, 2),
        })

    eligible_nearby.sort(key=lambda v: v["distance_km"])

    return eligible_nearby
