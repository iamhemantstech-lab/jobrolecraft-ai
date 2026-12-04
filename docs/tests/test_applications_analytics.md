# `tests/test_applications_analytics.py` — Documentation

## 1. Why This File Is Used
`tests/test_applications_analytics.py` verifies multi-user authorization isolation (ensuring User B receives `404` when touching User A's applications) and validates the SQL aggregation math (`stage_counts`, `avg_match_score`, `interview_conversion_rate_pct`, `by_company`) returned by `GET /api/v1/analytics/summary`.
