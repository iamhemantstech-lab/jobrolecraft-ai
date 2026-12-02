# `alembic/` & `alembic.ini` — Documentation

## 1. Why Alembic Is Used
Alembic is SQLAlchemy's **database schema migration tool** ("Git for your MySQL schema"). Unlike `Base.metadata.create_all()`, which only creates missing tables and ignores edits to existing tables, Alembic tracks schema versions in `alembic/versions/` and applies incremental `ALTER TABLE` / `CREATE TABLE` updates without losing existing data.

---

## 2. How Our Setup Works
- **`alembic.ini`:** Configures script location (`%(here)s/alembic`) and Python path (`prepend_sys_path = .`).
- **`alembic/env.py`:**
  - Imports `settings.DATABASE_URL` from `app.config` (so database credentials stay in `.env`, never hardcoded in `alembic.ini`).
  - Imports `Base` from `app.db.mysql` and `app.models` so Alembic discovers all 6 ORM tables (`users`, `refresh_tokens`, `resumes_meta`, `job_postings`, `applications`, `interview_sessions`).
  - Sets `target_metadata = Base.metadata` so `--autogenerate` can diff Python models against MySQL automatically.
- **`alembic/versions/`:** Stores each numbered migration script (`upgrade()` and `downgrade()` functions) that should be committed to Git.

---

## 3. Use Cases & Common Commands (Run via Docker)
- **Create a new migration after editing `app/models/*.py`:**
  ```powershell
  docker compose exec api alembic revision --autogenerate -m "describe change"
  ```
- **Apply all pending migrations to MySQL:**
  ```powershell
  docker compose exec api alembic upgrade head
  ```
- **Check current database revision:**
  ```powershell
  docker compose exec api alembic current
  ```
- **Roll back the latest migration:**
  ```powershell
  docker compose exec api alembic downgrade -1
  ```

---

## 4. Impact
- **Forgetting `import app.models` in `alembic/env.py`:** `Base.metadata` stays empty, and `--autogenerate` generates an empty migration with zero tables.
- **Not mounting `./alembic` in `docker-compose.yml`:** Migration files generated inside the container vanish when the container is rebuilt instead of staying in your Git repository.
- **Skipping `alembic upgrade head` after pulling or changing models:** MySQL schema falls out of sync with SQLAlchemy models, causing `Unknown column` or `Table doesn't exist` errors at runtime.
