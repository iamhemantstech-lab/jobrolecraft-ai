# `app/services/match_service.py` — Documentation

## 1. Why This File Is Used
`app/services/match_service.py` orchestrates matching across **MySQL (`resumes_meta`, `job_postings`, `applications`)**, **MongoDB (`parsed_resumes`, `parsed_jds`, `match_reports`, `rag_traces`)**, and **Qdrant (`resume_chunks`)**.

---

## 2. Key Functions
- **`create_or_update_match(user_id, resume_id, job_id, db)`:**
  - Validates ownership and ensures `resume.status == "ready"`.
  - Runs `run_hybrid_match(...)`.
  - Saves `match_reports` in MongoDB, creates or updates the `Application` row in MySQL (`match_score`, `match_report_mongo_id`), and logs `rag_traces` in MongoDB.
- **`get_match_report(application_id, user_id, db)`:** Loads the saved match report for an application owned by `user_id`.
- **`get_match_trace(application_id, user_id, db)`:** Loads the latest `rag_traces` observability document for that application.

---

## 3. Impact
- **Running a match before `resume.status == "ready"`:** Would search an empty Qdrant `resume_id` and falsely return `0%` semantic score.
- **Upserting `Application` cleanly:** Re-running a match on the same `(user_id, job_id, resume_id)` updates the existing application rather than creating duplicate rows.
