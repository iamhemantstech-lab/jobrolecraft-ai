from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db import Base, get_mysqldb
from app.main import app


@pytest.fixture()
def db_session():
    """Provide an isolated in-memory SQLite database session per test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    """Return a FastAPI TestClient wired to the isolated test DB with mocked lifespan."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_mysqldb] = override_get_db

    with (
        patch("app.main.init_qdrant_collections"),
        patch("app.main.mongo_client"),
        patch("app.main.qdrant_client"),
        TestClient(app) as test_client,
    ):
        yield test_client

    app.dependency_overrides.clear()


def register_and_login(
    client: TestClient,
    email: str = "test@example.com",
    password: str = "secret123",
    name: str = "Test User",
) -> dict[str, str]:
    """Helper to register a user, log in, and return Bearer auth headers."""
    client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    tokens = login_resp.json()
    return {
        "headers": {"Authorization": f"Bearer {tokens['access_token']}"},
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
    }
