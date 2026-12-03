# `app/routers/__init__.py` — Documentation

## 1. Why This File Is Used
`app/routers/__init__.py` aggregates all feature routers (`auth_router`, `user_router`, and upcoming `resumes`, `jobs`, `matches`, `applications`, `interviews`, `analytics` routers) into one versioned **`api_router`** prefixed with **`/api/v1`**.

---

## 2. Use Cases in Detail
- **API Versioning:** Every feature endpoint automatically lives under `/api/v1/...` without repeating `/api/v1` in individual router files.
- **Clean `main.py`:** `app/main.py` stays clean by calling `app.include_router(api_router)` once rather than importing every feature router directly.

---

## 3. Impact
- **Forgetting to include a new router here:** New endpoints won't appear in Swagger (`/docs`) and requests to them will return `404 Not Found`.
