# `app/main.py` — Documentation

## 1. Why This File Is Used
`app/main.py` is the **entry point** of the FastAPI application. Uvicorn loads `app` from this file (`uvicorn app.main:app`) to initialize startup/shutdown lifecycles, mount API routers, and expose top-level root and health-check endpoints.

---

## 2. How It Works
- **`lifespan(app: FastAPI)` (`@asynccontextmanager`):**
  - Runs **once on server startup** (before `yield`): calls `init_qdrant_collections()` to ensure `resume_chunks` and `job_chunks` exist in Qdrant before any request arrives.
  - Runs **once on server shutdown** (after `yield`): closes `mongo_client` and `qdrant_client` cleanly to release sockets.
- **`_probe_service(check)`:**
  - A small reusable helper that executes a DB health probe inside `try/except`, returning `"ok"` or `"error: <ExceptionType>"` without letting one failed database crash the whole endpoint.
- **`GET /`:**
  - Simple root endpoint returning app name and environment (`APP_ENV`).
- **`GET /health`:**
  - Injects a MySQL session via `Depends(get_mysqldb)` and actively tests all three datastores:
    1. **MySQL:** `db.execute(text("SELECT 1"))`
    2. **MongoDB:** `mongo_client.admin.command("ping")`
    3. **Qdrant:** `qdrant_client.get_collections()`
  - Returns **`200 OK`** (`{"status": "ok", ...}`) if all three succeed, or **`503 Service Unavailable`** (`{"status": "degraded", ...}`) if any datastore is down.

---

## 3. Use Cases in Detail
- **Container & Load Balancer Readiness:** Orchestrators and monitoring tools can hit `GET /health` to verify not only that Python is running, but that MySQL, MongoDB, and Qdrant are all reachable.
- **Automatic Vector Bootstrapping:** Ensures Qdrant collections are initialized automatically on fresh environments without needing manual curl/UI setup.
- **Router Mounting (Upcoming Steps):** `app.include_router(...)` will attach all `/api/v1` feature routers (`auth`, `resumes`, `jobs`, `matches`, `applications`, `interviews`, `analytics`) here.

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **Removing `init_qdrant_collections()` from `lifespan`:** On a fresh Qdrant volume (`docker compose down -v`), resume/job vector upserts and searches will fail with collection-not-found errors.
- **Returning `200 OK` unconditionally in `/health`:** Hides broken database connections during startup or deployment; returning `503` makes failures immediately visible.
- **Passing `db.execute(...)` directly instead of `lambda: db.execute(...)` to `_probe_service`:** Python would evaluate the query *before* `_probe_service` enters its `try/except`, causing an unhandled `500` crash when a DB is down.
