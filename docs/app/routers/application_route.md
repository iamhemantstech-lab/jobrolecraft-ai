# `app/routers/application_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/application_route.py` exposes protected `/api/v1/applications` endpoints for creating, listing (with `?stage=` query filter), updating status, and deleting job applications.

---

## 2. Endpoints
- **`POST /api/v1/applications/` (`201 Created`):** Creates or fetches a tracked application.
- **`GET /api/v1/applications/`:** Lists applications enriched with job title, company, and resume name; supports optional `?stage=interview` filter.
- **`PATCH /api/v1/applications/{application_id}`:** Transitions application stage.
- **`DELETE /api/v1/applications/{application_id}`:** Deletes an application.
