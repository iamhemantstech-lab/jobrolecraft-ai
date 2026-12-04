# `app/schemas/resume.py` — Documentation

## 1. Why This File Is Used
`app/schemas/resume.py` defines the **Pydantic API response contracts** for resume endpoints (`/api/v1/resumes`). It cleanly exposes MySQL tracking fields (`status`, `error_message`, `mongo_doc_id`) while hiding internal server paths (`file_path`) and optionally embedding the parsed resume JSON fetched from MongoDB.

---

## 2. Schemas Defined
- **`ResumeUploadResponse`:** Returned immediately (`202 Accepted`) from `POST /resumes/upload` with `id`, `file_name`, `status="processing"`, and confirmation message.
- **`ResumeListItem`:** Used by `GET /resumes` to list a user's resumes with status, error details (if any), and timestamps. Uses `ConfigDict(from_attributes=True)` to serialize SQLAlchemy `ResumeMeta` rows directly—intentionally omitting `file_path` so server filesystem paths stay private.
- **`ResumeDetailResponse` (inherits `ResumeListItem`):** Used by `GET /resumes/{resume_id}` to combine MySQL metadata with `parsed_data: ParsedResumeSchema | None` loaded from MongoDB `parsed_resumes`.

---

## 3. Use Cases in Detail
- **Polling Async Status:** Frontend/client uploads a PDF, gets `id` + `status="processing"`, and polls `GET /resumes/{id}` until `status == "ready"` (when `parsed_data` appears) or `"failed"`.
- **Security Filtering:** Keeps internal container paths like `/code/uploads/42/...` out of API responses.

---

## 4. Impact
- **Returning `ResumeMeta` ORM model directly without `ResumeListItem`:** Exposes internal server filesystem `file_path` to external users.
- **Not making `parsed_data` optional (`| None`):** `GET /resumes/{id}` would crash with a `ValidationError` while the resume is still `"processing"` or `"failed"`.
