"""
backend/tests/conftest.py

Isolated SQLite pytest configuration for Community Skill Bank.
Guarantees zero writes or destructive operations against the configured PostgreSQL database.
"""

import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure isolated test environment BEFORE importing application modules
_TEST_DB_DIR = tempfile.mkdtemp(prefix="csb_pytest_")
_TEST_DB_PATH = os.path.join(_TEST_DB_DIR, "test_suite.db").replace("\\", "/")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["SECRET_KEY"] = "pytest-isolated-secret-key-minimum-32-chars-ok"
os.environ["ENVIRONMENT"] = "test"
os.environ["DISABLE_RATE_LIMIT"] = "true"

from app.main import app  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.dependencies import get_db  # noqa: E402
from app.models.user import User  # noqa: E402
from app.utils.security import hash_password, create_access_token  # noqa: E402

test_engine = create_engine(
    f"sqlite:///{_TEST_DB_PATH}",
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_database():
    """Recreate all tables before each test for deterministic isolation."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


@pytest.fixture()
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin_user(db_session):
    user = User(
        full_name="Commander Test Admin",
        email="admin.pytest@skillbank.org",
        hashed_password=hash_password("AdminPass123!"),
        role="admin",
        phone="555-0100",
        location="HQ Central",
        latitude=18.5204,
        longitude=73.8567,
        availability="available",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def skilled_volunteer(db_session):
    user = User(
        full_name="Alex Medic",
        email="alex.pytest@skillbank.org",
        hashed_password=hash_password("VolunteerPass123!"),
        role="skilled_volunteer",
        phone="555-0101",
        location="Sector Alpha",
        latitude=18.5250,
        longitude=73.8590,
        availability="available",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def citizen_volunteer(db_session):
    user = User(
        full_name="Sam Citizen",
        email="sam.pytest@skillbank.org",
        hashed_password=hash_password("CitizenPass123!"),
        role="citizen_volunteer",
        phone="555-0102",
        location="Sector Beta",
        latitude=18.5300,
        longitude=73.8600,
        availability="available",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def auth_headers_for(user: User) -> dict:
    token = create_access_token(data={"sub": str(user.id), "role": user.role, "email": user.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(admin_user):
    return auth_headers_for(admin_user)


@pytest.fixture()
def skilled_headers(skilled_volunteer):
    return auth_headers_for(skilled_volunteer)


@pytest.fixture()
def citizen_headers(citizen_volunteer):
    return auth_headers_for(citizen_volunteer)
