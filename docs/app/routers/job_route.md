# `app/routers/job_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/job_route.py` exposes the protected `/api/v1/jobs` endpoints for saving, listing, inspecting, and deleting target job postings.

---

## 2. Endpoints
- **`POST /api/v1/jobs/` (`201 Created`):** Submits a JD, triggers parsing + indexing across all 3 DBs, and returns `JobDetailResponse`.
- **`GET /api/v1/jobs/`:** Lists the authenticated user's saved job postings.
- **`GET /api/v1/jobs/{job_id}`:** Returns MySQL metadata + parsed JD requirements from MongoDB.
- **`DELETE /api/v1/jobs/{job_id}`:** Removes the job posting across MySQL, MongoDB, and Qdrant.

---

## 3. Impact
- **Router-level `Depends(get_current_user)`:** Guarantees every job posting is strictly scoped to its creator (`current_user.id`).
