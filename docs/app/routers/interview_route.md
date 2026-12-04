# `app/routers/interview_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/interview_route.py` exposes protected `/api/v1/interviews` endpoints for running resume-grounded mock interviews.

---

## 2. Endpoints
- **`POST /api/v1/interviews/start` (`201 Created`):** Starts a session for an `application_id` and returns Question #1.
- **`POST /api/v1/interviews/{session_id}/answer`:** Submits an answer, receives AI score + feedback, and advances or completes the session.
- **`GET /api/v1/interviews/{session_id}`:** Retrieves the full session status and Q&A transcript.
