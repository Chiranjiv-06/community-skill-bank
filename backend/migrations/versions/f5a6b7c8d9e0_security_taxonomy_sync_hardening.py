"""security_taxonomy_sync_hardening

Revision ID: f5a6b7c8d9e0
Revises: e4f5a6b7c8d9
Create Date: 2026-12-27 21:00:00.000000

Additive, non-destructive migration for:
1. password_reset_tokens table (SHA-256 single-use expiring reset tokens)
2. sync_action_logs table (persistent client_action_id idempotency ledger)
3. emergency_requirements.requires_verification flag
4. Safe in-place normalization of skill categories, proficiencies, and volunteer availability
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f5a6b7c8d9e0"
down_revision: Union[str, Sequence[str], None] = "e4f5a6b7c8d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CATEGORY_UPDATES = {
    "Medical & Trauma Care": "Medical & First Aid",
    "Medical & Healthcare": "Medical & First Aid",
    "Medical": "Medical & First Aid",
    "First Aid": "Medical & First Aid",
    "Search & Rescue (SAR)": "Search & Rescue",
    "Water & Flood Defense": "Search & Rescue",
    "Hazardous Materials & Safety": "Firefighting & Hazard Control",
    "Logistics & Supply Distribution": "Logistics & Transportation",
    "Heavy Equipment & Operations": "Technical, Electrical & Mechanics",
    "Shelter Management & Food Relief": "Shelter & Food Management",
    "Emergency Communications & Radio": "Communications & IT",
    "Mental Health & Crisis Counseling": "Psychological & Community Support",
    "Community Outreach & Evacuation": "Psychological & Community Support",
    "General Emergency": "General Emergency Assistance",
    "General": "General Emergency Assistance",
    "Incident Command & Coordination": "General Emergency Assistance",
}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    # 1. Create password_reset_tokens table if absent
    if "password_reset_tokens" not in tables:
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), primary_key=True, index=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("token_hash", sa.String(length=128), nullable=False, unique=True, index=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
        )

    # 2. Create sync_action_logs table if absent
    if "sync_action_logs" not in tables:
        op.create_table(
            "sync_action_logs",
            sa.Column("id", sa.Integer(), primary_key=True, index=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("client_action_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("action_type", sa.String(length=64), nullable=False),
            sa.Column("outcome", sa.String(length=32), nullable=False),
            sa.Column("message", sa.String(length=255), nullable=True),
            sa.Column("result_json", sa.JSON(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
            sa.UniqueConstraint("user_id", "client_action_id", name="uq_sync_user_action"),
        )

    # 3. Add requires_verification column to emergency_requirements if absent
    if "emergency_requirements" in tables:
        req_cols = {c["name"] for c in inspector.get_columns("emergency_requirements")}
        if "requires_verification" not in req_cols:
            op.add_column(
                "emergency_requirements",
                sa.Column(
                    "requires_verification",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.text("false"),
                ),
            )

    # 4. Safe, in-place taxonomy & availability standardization on existing rows
    if "skills" in tables:
        for legacy_val, canon_val in CATEGORY_UPDATES.items():
            bind.execute(
                sa.text(
                    "UPDATE skills SET category = :canon WHERE LOWER(TRIM(category)) = LOWER(:legacy)"
                ),
                {"canon": canon_val, "legacy": legacy_val},
            )
        bind.execute(
            sa.text(
                "UPDATE skills SET proficiency = LOWER(TRIM(proficiency)) "
                "WHERE LOWER(TRIM(proficiency)) IN ('beginner', 'intermediate', 'advanced', 'expert')"
            )
        )

    if "emergency_requirements" in tables:
        for legacy_val, canon_val in CATEGORY_UPDATES.items():
            bind.execute(
                sa.text(
                    "UPDATE emergency_requirements SET skill_category = :canon "
                    "WHERE LOWER(TRIM(skill_category)) = LOWER(:legacy)"
                ),
                {"canon": canon_val, "legacy": legacy_val},
            )
        bind.execute(
            sa.text(
                "UPDATE emergency_requirements SET min_proficiency = LOWER(TRIM(min_proficiency)) "
                "WHERE LOWER(TRIM(min_proficiency)) IN ('beginner', 'intermediate', 'advanced', 'expert')"
            )
        )

    if "users" in tables:
        bind.execute(
            sa.text(
                "UPDATE users SET availability = 'unavailable' "
                "WHERE availability IS NOT NULL AND ("
                "LOWER(availability) LIKE '%unavailable%' OR "
                "LOWER(availability) LIKE '%stand-down%' OR "
                "LOWER(availability) LIKE '%offline%')"
            )
        )
        bind.execute(
            sa.text(
                "UPDATE users SET availability = 'busy' "
                "WHERE availability IS NOT NULL AND availability NOT IN ('available', 'unavailable') AND ("
                "LOWER(availability) LIKE '%busy%' OR "
                "LOWER(availability) LIKE '%on-call%' OR "
                "LOWER(availability) LIKE '%weekend%')"
            )
        )
        bind.execute(
            sa.text(
                "UPDATE users SET availability = 'available' "
                "WHERE availability IS NOT NULL AND LOWER(availability) LIKE '%available%' "
                "AND LOWER(availability) NOT LIKE '%unavailable%'"
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "emergency_requirements" in tables:
        req_cols = {c["name"] for c in inspector.get_columns("emergency_requirements")}
        if "requires_verification" in req_cols:
            op.drop_column("emergency_requirements", "requires_verification")

    if "sync_action_logs" in tables:
        op.drop_table("sync_action_logs")

    if "password_reset_tokens" in tables:
        op.drop_table("password_reset_tokens")
