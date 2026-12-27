"""
backend/app/database/init_db.py

Reproducible database initialization helper:
- On an empty/fresh database: creates all registered SQLAlchemy tables and
  stamps Alembic to 'head'.
- On an existing database: invokes `alembic upgrade head` safely without
  dropping or destroying existing rows.

Usage:
    python -m app.database.init_db
"""

import os
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.database.base import Base
from app.database.database import engine

# Import all models so Base.metadata has the complete schema graph
from app.models.user import User  # noqa: F401
from app.models.models import Skill, Emergency  # noqa: F401
from app.models.volunteer_profile import VolunteerProfile  # noqa: F401
from app.models.emergency_requirement import EmergencyRequirement  # noqa: F401
from app.models.emergency_assignment import EmergencyAssignment  # noqa: F401
from app.models.volunteer_certification import VolunteerCertification  # noqa: F401
from app.models.volunteer_training import VolunteerTraining  # noqa: F401
from app.models.assignment_feedback import AssignmentFeedback  # noqa: F401
from app.models.community_activity import CommunityActivity  # noqa: F401
from app.models.community_participation import CommunityParticipation  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.models.knowledge_document import KnowledgeDocument  # noqa: F401
from app.models.simulation import SimulationScenario, SimulationRequirement, SimulationResult  # noqa: F401
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.password_reset_token import PasswordResetToken  # noqa: F401
from app.models.sync_action_log import SyncActionLog  # noqa: F401


def initialize_database(target_engine=engine, alembic_ini_path: str | None = None) -> str:
    """
    Safely initialize or upgrade the target database.
    Returns one of: 'initialized_fresh', 'upgraded_existing'.
    """
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ini_path = alembic_ini_path or os.path.join(backend_dir, "alembic.ini")

    cfg = Config(ini_path)
    cfg.set_main_option("sqlalchemy.url", target_engine.url.render_as_string(hide_password=False))

    inspector = inspect(target_engine)
    tables = set(inspector.get_table_names())

    if "users" not in tables:
        Base.metadata.create_all(bind=target_engine)
        command.stamp(cfg, "head")
        return "initialized_fresh"

    if "alembic_version" not in tables and "sync_action_logs" in tables:
        command.stamp(cfg, "head")
        return "stamped_existing_complete"

    command.upgrade(cfg, "head")
    return "upgraded_existing"


if __name__ == "__main__":
    outcome = initialize_database()
    print(f"Database initialization status: {outcome}")
