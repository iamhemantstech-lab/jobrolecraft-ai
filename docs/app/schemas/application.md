# `app/schemas/application.py` — Documentation

## 1. Why This File Is Used
`app/schemas/application.py` defines Pydantic models for tracking job applications across funnel stages and returning SQL-aggregated analytics summaries.

---

## 2. Schemas Defined
- **`ApplicationStage` (`Literal`):** Restricts application statuses strictly to `"saved"`, `"applied"`, `"interview"`, `"offer"`, or `"rejected"`.
- **`ApplicationCreate` / `ApplicationStatusUpdate`:** Validates application creation and `PATCH` stage transitions.
- **`ApplicationResponse`:** Combines `Application` fields with `job_title`, `company`, and `resume_file_name` from SQL `JOIN`s.
- **`CompanyBreakdownItem` & `AnalyticsSummaryResponse`:** Shapes stage counts, average match score, interview conversion rate, interview averages, and per-company breakdowns.

---

## 3. Impact
- **Using raw `str` instead of `Literal` for `status`:** Allows typos like `"interveiw"` to silently enter MySQL and break SQL `CASE WHEN` analytics counts.
