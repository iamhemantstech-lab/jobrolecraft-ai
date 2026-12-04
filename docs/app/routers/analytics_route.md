# `app/routers/analytics_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/analytics_route.py` exposes `GET /api/v1/analytics/summary`, returning SQL-computed funnel statistics and company breakdowns for the authenticated user.

---

## 2. Endpoints
- **`GET /api/v1/analytics/summary`:** Returns total applications, stage counts, average match score, interview conversion rate, mock interview stats, and per-company breakdown.
