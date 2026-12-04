# `app/services/resume_service.py` — Documentation

## 1. Why This File Is Used
`app/services/resume_service.py` is the **multi-database orchestrator** for resumes. It coordinates **MySQL (`resumes_meta`)**, **MongoDB (`parsed_resumes`)**, **Qdrant (`resume_chunks`)**, and local uploaded files so all three databases stay consistent during async upload, retry, retrieval, and deletion.

---

## 2. Key Functions
- **`create_resume_record(user_id, file_name, file_path, db)`:** Inserts the initial MySQL row with `status="processing"` so the HTTP endpoint can return `202 Accepted` immediately.
- **`process_resume_background(resume_id)`:**
  - Opens its **own** `LocalSession()` inside `try / finally: db.close()`.
  - Extracts PDF/TXT text → parses JSON via Gemini (`parse_resume_with_llm`) → stores/updates document in MongoDB `parsed_resumes` → builds section chunks & embeds locally (`embed_texts`) → clears old Qdrant points for that `resume_id` → upserts vectors into Qdrant `resume_chunks` with `{user_id, resume_id, section, text}`.
  - Sets `status="ready"` + `mongo_doc_id` on success, or rolls back and sets `status="failed"` + `error_message` on failure.
- **`list_user_resumes` / `get_resume_detail`:** Queries MySQL rows filtered strictly by `user_id`, and merges `parsed_data` from MongoDB for single-resume detail responses.
- **`mark_resume_reprocessing`:** Resets `status="processing"` and clears `error_message` before retrying a failed upload.
- **`delete_resume`:** Cleans up Qdrant points (filtered by `user_id` + `resume_id`), MongoDB document, uploaded file on disk, and MySQL row.

---

## 3. Use Cases in Detail
- **Non-Blocking Uploads:** Keeps API response times under ~50ms while heavy PDF/LLM/embedding work runs asynchronously.
- **Idempotent Retries:** `_delete_resume_qdrant_points` + Mongo `replace_one` ensure reprocessing a resume never creates duplicate vectors or orphan Mongo documents.
- **Zero Ghost Vectors:** Deleting a resume removes vectors from Qdrant and documents from MongoDB alongside MySQL.

---

## 4. Impact
- **Reusing the HTTP request's `db` session inside `BackgroundTasks`:** Causes `Session is closed` errors because `get_mysqldb()` closes `db` as soon as `202` is sent.
- **Omitting `user_id` in Qdrant/MongoDB/MySQL filters:** Risks cross-user data exposure or deletion of another user's resume.
- **Not storing `status="failed"` with `error_message`:** Leaves failed uploads stuck in `"processing"` forever with no debugging trail.
