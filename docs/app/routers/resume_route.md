# `app/routers/resume_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/resume_route.py` exposes the protected **HTTP endpoints for resume management** under `/api/v1/resumes`. It validates uploaded files, enforces authenticated ownership (`get_current_user`), triggers async `BackgroundTasks` ingestion, and delegates all MySQL/MongoDB/Qdrant coordination to `resume_service`.

---

## 2. Endpoints
- **`POST /api/v1/resumes/upload` (`202 Accepted`):** Validates `.pdf`/`.txt` extension and `<= 5 MB` size, sanitizes filename with `Path(...).name`, saves under `uploads/<user_id>/`, creates a MySQL `"processing"` row, and queues `process_resume_background`.
- **`GET /api/v1/resumes/`:** Lists the authenticated user's uploaded resumes and statuses.
- **`GET /api/v1/resumes/{resume_id}`:** Returns MySQL status merged with parsed resume JSON from MongoDB (`404` if missing or owned by another user).
- **`POST /api/v1/resumes/{resume_id}/reprocess` (`202 Accepted`):** Resets a failed or stale resume to `"processing"` and re-queues background extraction + vector indexing.
- **`DELETE /api/v1/resumes/{resume_id}`:** Deletes the resume across Qdrant, MongoDB, disk, and MySQL.

---

## 3. Use Cases in Detail
- **Responsive UI:** Returning `202 Accepted` immediately prevents browser/HTTP timeouts while Gemini and `fastembed` process the file in the background.
- **Path Traversal Protection:** Stripping directory components via `Path(file.filename).name` blocks malicious filenames such as `../../app/main.py`.

---

## 4. Impact
- **Skipping file extension or size limits:** Allows oversized files or arbitrary binaries to crash PDF parsing or exhaust container disk/memory.
- **Running `process_resume_background` synchronously inside the route:** Forces every upload request to block for 5–15 seconds.
