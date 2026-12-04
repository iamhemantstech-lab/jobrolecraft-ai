# `tests/conftest.py` — Documentation

## 1. Why This File Is Used
`tests/conftest.py` provides fast, isolated **Pytest fixtures** (`db_session`, `client`, and `register_and_login`) so the entire test suite runs in under a second without touching live MySQL, MongoDB, or Qdrant data.

---

## 2. How It Works
- **`db_session`:** Spins up an in-memory SQLite database per test (`StaticPool`), creates all SQLAlchemy tables from `Base.metadata`, yields the session, and tears everything down cleanly after each test.
- **`client`:** Overrides FastAPI's `get_mysqldb` dependency with `db_session` and patches startup/shutdown DB calls (`init_qdrant_collections`, `mongo_client`, `qdrant_client`) inside `TestClient(app)`.
- **`register_and_login`:** Reusable helper to create a user, log in, and return Bearer headers + refresh tokens.

---

## 3. Impact
- **Running tests directly against live MySQL without `dependency_overrides`:** Pollutes real development rows and makes tests fail whenever Docker containers are offline.
