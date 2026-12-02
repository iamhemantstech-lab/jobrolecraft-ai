# `app/db/mysql.py` — Documentation

## 1. Why This File Is Used
`app/db/mysql.py` configures the **SQLAlchemy relational database engine, session factory, ORM base class, and per-request session dependency** for MySQL. MySQL serves as the transactional, relational source of truth for users, refresh tokens, resume processing states, job postings, application pipelines, and SQL analytics.

---

## 2. Key Components
- **`engine = create_engine(DATABASE_URL, pool_pre_ping=True)`:**
  - Creates the SQLAlchemy Engine and internal connection pool pointing to MySQL.
  - `pool_pre_ping=True` runs a lightweight liveness check before handing a pooled connection to a request—preventing `"MySQL server has gone away"` errors after idle periods.
- **`LocalSession = sessionmaker(autoflush=False, autocommit=False, bind=engine)`:**
  - Session factory bound to `engine`. Explicit `commit()` / `rollback()` keeps multi-step database changes atomic.
- **`Base = declarative_base()`:**
  - Shared parent class for all SQLAlchemy ORM models in `app/models/`. Registering models on `Base` populates `Base.metadata`, which **Alembic** inspects to generate schema migrations.
- **`get_mysqldb()` (Generator Dependency):**
  - Opens a fresh `LocalSession()` per HTTP request, `yield`s it to the FastAPI route, and **always** closes it in `finally: db.close()` so connections return cleanly to the pool even if an error occurs.

---

## 3. Use Cases in Detail
- **Protected & Auth Endpoints:** Querying `users` and storing/revoking `refresh_tokens`.
- **State Machine Tracking:** Creating and updating `resumes_meta` (`processing → ready | failed`) and `applications` (`saved → applied → interview → offer`).
- **Background Tasks:** Note that FastAPI `BackgroundTasks` outlive the HTTP request—so background workers must open and close their **own** `LocalSession()` directly rather than reusing the request's `get_mysqldb()` session (which closes as soon as the `202` response is sent!).
- **Alembic Migrations:** `alembic/env.py` imports `Base` from this file to detect table changes.

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **Omitting `pool_pre_ping=True`:** Long-lived containers can drop idle TCP connections to MySQL and cause intermittent `OperationalError` crashes on the next request.
- **Using `return` instead of `yield ... finally: db.close()` in `get_mysqldb()`:** Leaks open MySQL sessions on every request until the connection pool is exhausted and the API hangs.
- **Setting `autocommit=True`:** Breaks transactional rollbacks—half-completed updates could be saved if an exception occurs mid-service.
- **Wrong import path (`from config import ...` instead of `from app.config import ...`):** Causes `ModuleNotFoundError` when running `uvicorn app.main:app` or `alembic`.
