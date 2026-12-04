# `app/services/application_service.py` — Documentation

## 1. Why This File Is Used
`app/services/application_service.py` manages the **job application pipeline** and executes **relational SQL aggregations** (`JOIN`, `GROUP BY`, `CASE WHEN`, `AVG`, `COUNT`) directly inside MySQL without loading rows into Python loops.

---

## 2. Key Functions
- **`create_application`:** Validates ownership of `resume_id` and `job_id` and creates (or returns existing) `Application`.
- **`list_applications`:** Performs a 3-table SQL `JOIN` (`applications` + `job_postings` + `resumes_meta`) with optional `status` filtering.
- **`update_application_status` / `delete_application`:** Updates stage or deletes application (`CASCADE` removes child `interview_sessions`).
- **`get_analytics_summary`:** Runs conditional SQL aggregation (`CASE WHEN status = ...`), interview average aggregation, and `GROUP BY company` directly in MySQL.

---

## 3. Impact
- **Computing counts/averages in Python instead of SQL `SUM(CASE ...)` / `GROUP BY`:** Fails to scale when rows grow and misses an opportunity to demonstrate real SQL proficiency.
