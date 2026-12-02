# `app/models/resume.py` — Documentation

## 1. Why This File Is Used
Defines the **`resumes_meta`** table in MySQL (`ResumeMeta`). It tracks ownership, file location, and the **async ingestion state machine** (`processing → ready | failed`) for uploaded resumes, while linking each row to its full parsed JSON in MongoDB (`mongo_doc_id`).

---

## 2. Columns & Constraints
- `id`: Primary key (`Integer`, indexed).
- `user_id`: Foreign key → `users.id` (`ondelete="CASCADE"`, indexed).
- `file_name` & `file_path`: Original uploaded filename and local storage path.
- `mongo_doc_id`: String `_id` of the corresponding document in MongoDB `parsed_resumes` (nullable until parsing succeeds).
- `status`: Lifecycle state (`processing`, `ready`, `failed`), defaults to `"processing"`.
- `error_message`: Stores failure reason if background parsing or Qdrant indexing throws an exception (`Text`, nullable).
- `created_at` & `updated_at`: UTC timestamps (`updated_at` auto-refreshes on row updates).

---

## 3. Use Cases in Detail
- **Async Upload (`POST /resumes/upload`):** Immediately inserts a row with `status="processing"` and returns `202 Accepted` so the HTTP request doesn't block during PDF parsing & embedding.
- **Background Worker:** Updates `mongo_doc_id` and sets `status="ready"` when Qdrant vectors finish upserting—or `status="failed"` + `error_message` on error.
- **Retry & Matching Guard:** Allows `POST /resumes/{id}/reprocess` for failed resumes and prevents `/matches` from running on resumes that aren't `"ready"` yet.

---

## 4. Impact
- **Without `status` & `error_message`:** If Qdrant or PDF parsing fails in a background task, the user never knows why their resume doesn't match any jobs.
- **Missing `mongo_doc_id` link:** MySQL cannot locate the full parsed JSON sections stored in MongoDB `parsed_resumes`.
