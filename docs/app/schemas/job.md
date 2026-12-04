# `app/schemas/job.py` — Documentation

## 1. Why This File Is Used
`app/schemas/job.py` defines the Pydantic request and response contracts for target job descriptions (`/api/v1/jobs`). It validates raw JD inputs and shapes responses combining MySQL `JobPosting` metadata with MongoDB `parsed_jds` data.

---

## 2. Schemas Defined
- **`JobCreate`:** Validates `title`, `company`, optional `experience_level`, and raw `description` (minimum 20 characters).
- **`JobListItem`:** Lightweight list item serialized directly from MySQL `JobPosting` (`from_attributes=True`).
- **`JobDetailResponse` (inherits `JobListItem`):** Adds `parsed_data: ParsedJDSchema | None` fetched from MongoDB `parsed_jds`.

---

## 3. Use Cases in Detail
- **Submitting JDs (`POST /jobs`):** Rejects empty/too-short descriptions before calling Gemini.
- **Listing vs. Detail Separation:** `GET /jobs` stays fast by querying only MySQL, while `GET /jobs/{id}` enriches the response with MongoDB's structured requirements.

---

## 4. Impact
- **Including full raw JD arrays in list queries:** Would require hitting MongoDB for every list item unnecessarily.
