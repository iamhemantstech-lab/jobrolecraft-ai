# `app/services/job_service.py` — Documentation

## 1. Why This File Is Used
`app/services/job_service.py` coordinates **MongoDB (`parsed_jds`)**, **MySQL (`job_postings`)**, and **Qdrant (`job_chunks`)** when creating, listing, inspecting, and deleting target job descriptions.

---

## 2. Key Functions
- **`create_job(user_id, job_data, db)`:** Parses JD with Gemini → inserts into MongoDB `parsed_jds` → saves `JobPosting` in MySQL → backfills `job_id` into MongoDB → embeds & upserts chunks into Qdrant `job_chunks`. Includes full rollback/cleanup across all 3 stores if any step fails.
- **`list_user_jobs` / `get_job_detail`:** Queries MySQL rows owned by `user_id` and merges parsed JD arrays from MongoDB for detail responses.
- **`delete_job`:** Cleans up Qdrant points (filtered by `user_id` + `job_id`), MongoDB `parsed_jds`, and MySQL `job_postings`.

---

## 3. Use Cases in Detail
- **Atomic Rollback Across 3 DBs:** If Qdrant fails after MongoDB and MySQL inserts, the `except` block deletes the partial MongoDB doc, Qdrant points, and MySQL row so no orphan state remains.

---

## 4. Impact
- **Without cross-DB rollback in `create_job`:** A failed Qdrant upsert would leave a `JobPosting` row in MySQL with zero vectors in Qdrant.
- **Deleting only from MySQL:** Leaves stale vectors in `job_chunks` and unused JSON in `parsed_jds`.
