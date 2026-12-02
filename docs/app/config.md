# `app/config.py` — Documentation

## 1. Why This File Is Used
`app/config.py` centralizes all environment configuration using Pydantic's `BaseSettings`. Instead of scattering `os.getenv(...)` calls and hardcoded secrets across routers, database files, and RAG pipelines, the entire application reads validated, strongly typed settings from one singleton `settings` object.

---

## 2. How It Works
- `BASE_DIR = Path(__file__).resolve().parent.parent`: Points to the `JobRoleCraft AI/` root directory (one level above `app/`), so `.env` resolves reliably no matter where commands are launched from.
- `class Settings(BaseSettings)`:
  - **Required fields (no default):** `DATABASE_URL`, `MONGO_URI`, `JWT_SECRET_KEY`. If any of these are missing from `.env` or OS environment variables, the app fails loudly at startup instead of failing later at runtime.
  - **Typed defaults:** Fields like `QDRANT_PORT: int = 6333`, `ACCESS_TOKEN_EXPIRE_MINUTES: int = 15`, and `REFRESH_TOKEN_EXPIRE_DAYS: int = 7` are automatically parsed as integers by Pydantic.
  - **LLM & Embeddings config:** `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and `EMBEDDING_MODEL` allow swapping AI models via `.env` without editing Python code.
- `model_config = SettingsConfigDict(..., extra="ignore")`: Loads `.env` in UTF-8 and safely ignores extra `.env` keys meant only for Docker Compose (such as `MYSQL_ROOT_PASSWORD`).
- `settings = Settings()`: Instantiated once on import and shared across the project.

---

## 3. Use Cases in Detail
- **Database Clients (`app/db/*.py`):** Read `settings.DATABASE_URL`, `settings.MONGO_URI`, `settings.MONGO_DB_NAME`, `settings.QDRANT_HOST`, and `settings.QDRANT_PORT`.
- **Authentication & JWT (`app/utils/`):** Read `settings.JWT_SECRET_KEY`, `settings.JWT_ALGORITHM`, and token expiration durations.
- **RAG & LLM Factory (`app/rag/`):** Read `settings.LLM_PROVIDER`, `settings.GEMINI_API_KEY`, `settings.GEMINI_MODEL`, and `settings.EMBEDDING_MODEL`.
- **Alembic Migrations (`alembic/env.py`):** Injects `settings.DATABASE_URL` dynamically so DB credentials are never duplicated in `alembic.ini`.

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **Wrong `BASE_DIR` (e.g., `.parent` instead of `.parent.parent`):** When running outside Docker (local `pytest` or `uvicorn`), Pydantic looks for `app/.env` instead of the root `.env` and fails to load config.
- **Using `str` instead of `int` for ports/minutes:** Passing string values to `QdrantClient(port=...)` or `timedelta(minutes=...)` causes runtime `TypeError`s.
- **Putting empty string `""` defaults on `DATABASE_URL` or `JWT_SECRET_KEY`:** Hides missing `.env` configuration during startup and causes confusing crashes later (or insecure empty JWT signing keys).
- **Precedence order:** Real OS environment variables (including `docker-compose.yml` `env_file`) override `.env`, which overrides class defaults.
