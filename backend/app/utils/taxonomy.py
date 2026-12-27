"""
app/utils/taxonomy.py

Canonical disaster-response taxonomy, proficiency tiers, and availability
normalization shared across skills, emergency requirements, matching,
recommendations, user profiles, and disaster simulations.
"""

from typing import Dict, Optional, Tuple

CANONICAL_SKILL_CATEGORIES: Tuple[str, ...] = (
    "Medical & First Aid",
    "Search & Rescue",
    "Firefighting & Hazard Control",
    "Logistics & Transportation",
    "Technical, Electrical & Mechanics",
    "Shelter & Food Management",
    "Communications & IT",
    "Psychological & Community Support",
    "General Emergency Assistance",
)

# Case-insensitive alias mapping from legacy / UI-variant labels to canonical categories
CATEGORY_ALIASES: Dict[str, str] = {
    "medical & first aid": "Medical & First Aid",
    "medical & trauma care": "Medical & First Aid",
    "medical & healthcare": "Medical & First Aid",
    "medical": "Medical & First Aid",
    "first aid": "Medical & First Aid",
    "search & rescue": "Search & Rescue",
    "search & rescue (sar)": "Search & Rescue",
    "water & flood defense": "Search & Rescue",
    "firefighting & hazard control": "Firefighting & Hazard Control",
    "hazardous materials & safety": "Firefighting & Hazard Control",
    "logistics & transportation": "Logistics & Transportation",
    "logistics & supply distribution": "Logistics & Transportation",
    "technical, electrical & mechanics": "Technical, Electrical & Mechanics",
    "heavy equipment & operations": "Technical, Electrical & Mechanics",
    "shelter & food management": "Shelter & Food Management",
    "shelter management & food relief": "Shelter & Food Management",
    "communications & it": "Communications & IT",
    "emergency communications & radio": "Communications & IT",
    "psychological & community support": "Psychological & Community Support",
    "mental health & crisis counseling": "Psychological & Community Support",
    "community outreach & evacuation": "Psychological & Community Support",
    "general emergency assistance": "General Emergency Assistance",
    "general emergency": "General Emergency Assistance",
    "general": "General Emergency Assistance",
    "incident command & coordination": "General Emergency Assistance",
}

PROFICIENCY_TIERS: Dict[str, int] = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
    "expert": 4,
}

CANONICAL_AVAILABILITY_VALUES: Tuple[str, ...] = (
    "available",
    "busy",
    "unavailable",
)


def normalize_category(value: Optional[str]) -> str:
    """Normalize skill/requirement category to canonical title if known, else stripped original."""
    if not value:
        return "General Emergency Assistance"
    cleaned = value.strip()
    lowered = cleaned.lower()
    return CATEGORY_ALIASES.get(lowered, cleaned)


def normalize_proficiency(value: Optional[str]) -> str:
    """Normalize proficiency string to canonical lowercase tier."""
    if not value:
        return "intermediate"
    lowered = value.strip().lower()
    return lowered if lowered in PROFICIENCY_TIERS else "intermediate"


def normalize_availability(value: Optional[str]) -> Optional[str]:
    """
    Normalize availability values into canonical {'available', 'busy', 'unavailable'}.
    Returns None when unset.
    """
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not cleaned:
        return None
    if cleaned in CANONICAL_AVAILABILITY_VALUES:
        return cleaned
    if "unavailable" in cleaned or "stand-down" in cleaned or "offline" in cleaned:
        return "unavailable"
    if (
        "busy" in cleaned
        or "on-call" in cleaned
        or "weekend" in cleaned
        or "evening" in cleaned
        or "drill" in cleaned
        or "limited" in cleaned
    ):
        return "busy"
    if "available" in cleaned or "24/7" in cleaned or "ready" in cleaned:
        return "available"
    return cleaned
