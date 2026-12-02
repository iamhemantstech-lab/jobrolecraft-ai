# `app/models/job.py` — Documentation

## 1. Why This File Is Used
Defines the **`job_postings`** table in MySQL (`JobPosting`). It stores lightweight relational metadata for target job descriptions saved by a user, linked to the full extracted requirements (`must_have`, `nice_to_have`, `responsibilities`) in MongoDB via `mongo_doc_id`.

---

## 2. Columns & Constraints
- `id`: Primary key (`Integer`, indexed).
- `user_id`: Foreign key → `users.id` (`ondelete="CASCADE"`, indexed).
- `title`: Job title (`String(200)`, required).
- `company`: Company name (`String(200)`, required).
- `experience_level`: Optional seniority tag (`String(50)`, e.g., `"Junior"`, `"Mid"`, `"Senior"`).
- `mongo_doc_id`: String `_id` pointing to MongoDB `parsed_jds` (nullable).
- `created_at`: UTC timestamp (`DateTime`).

---

## 3. Use Cases in Detail
- **Saving Target JDs (`POST /jobs`):** Stores searchable SQL fields (`title`, `company`, `experience_level`) in MySQL, detailed requirement arrays in MongoDB, and requirement vectors in Qdrant `job_chunks`.
- **Application Linking:** `Application.job_id` references `job_postings.id` so users can compare multiple resumes against the same job or track one job across interview stages.

---

## 4. Impact
- **Without `user_id` ownership:** Users could view or match against another user's private job postings.
- **Storing raw multi-paragraph JDs and nested skill arrays directly in MySQL:** Makes SQL schema rigid; splitting metadata (MySQL) and variable requirements (MongoDB) keeps both stores clean.
