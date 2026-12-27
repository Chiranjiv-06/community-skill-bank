"""
app/models/sync_action_log.py

Persistent idempotency ledger for offline synchronization batch actions.
Ensures duplicate client_action_id submissions for the same user are never
applied twice across server restarts or retries.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)

from app.database.base import Base


class SyncActionLog(Base):
    __tablename__ = "sync_action_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "client_action_id", name="uq_sync_user_action"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    client_action_id = Column(String(128), nullable=False, index=True)
    action_type = Column(String(64), nullable=False)
    outcome = Column(String(32), nullable=False)  # accepted | conflict | rejected
    message = Column(String(255), nullable=True)
    result_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
