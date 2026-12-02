# `app/models/applications.py` — Documentation

## 1. Why This File Is Used
Defines the **`applications`** table in MySQL (`Application`). It connects a `User`, a `JobPosting`, and a `ResumeMeta` into a single tracked job application—storing the pipeline stage, numeric `match_score`, and link to the detailed RAG report in MongoDB.

---

## 2. Columns & Constraints
- `id`: Primary key (`Integer`, indexed).
- `user_id`: Foreign key → `users.id` (`ondelete="CASCADE"`, indexed).
- `job_id`: Foreign key → `job_postings.id` (`ondelete="CASCADE"`, indexed).
- `resume_id`: Foreign key → `resumes_meta.id` (`ondelete="CASCADE"`, indexed).
- `status`: Application stage (`saved`, `applied`, `interview`, `offer`, `rejected`), defaults to `"saved"`.
- `match_score`: Numeric 0–100 hybrid RAG match score (`Float`, nullable).
- `match_report_mongo_id`: String `_id` pointing to MongoDB `match_reports` (nullable).
- `created_at` & `updated_at`: UTC timestamps.

---

## 3. Use Cases in Detail
- **Job Hunt Funnel Tracking (`PATCH /applications/{id}`):** Moves an application from `saved → applied → interview → offer`.
- **SQL Funnel Analytics (`GET /analytics/summary`):** Enables fast relational `JOIN`s and `GROUP BY` / `CASE WHEN` queries in MySQL to compute stage counts, conversion rates, and average `match_score` per outcome.
- **Mock Interview Anchor:** `InterviewSession` attaches to an `application_id` so practice interviews know both the resume and job involved.

---

## 4. Impact
- **Without `match_score` as a numeric MySQL column:** Computing average match scores or correlating match scores with interview callbacks would require scanning large JSON reports in MongoDB instead of a fast SQL aggregation.
- **Missing `ondelete="CASCADE"` on foreign keys:** Deleting a resume or job posting would fail with a MySQL foreign-key constraint error.
