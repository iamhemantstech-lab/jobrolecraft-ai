# `app/routers/match_route.py` — Documentation

## 1. Why This File Is Used
`app/routers/match_route.py` exposes the protected `/api/v1/matches` endpoints for running hybrid RAG matches, reading saved match reports, and inspecting RAG observability traces.

---

## 2. Endpoints
- **`POST /api/v1/matches/`:** Runs a hybrid RAG match between `{ resume_id, job_id }` and returns `MatchReportResponse` (`404` if resume/job missing, `400` if resume isn't `"ready"`).
- **`GET /api/v1/matches/{application_id}`:** Retrieves the saved match report from MongoDB.
- **`GET /api/v1/matches/{application_id}/trace`:** Retrieves retrieved chunks, cosine similarity scores, and latencies from MongoDB `rag_traces`.

---

## 3. Impact
- **Exposing `/trace`:** Gives engineers and interviewers direct visibility into retrieval quality, cosine scores, and Qdrant vs. Gemini latency.
