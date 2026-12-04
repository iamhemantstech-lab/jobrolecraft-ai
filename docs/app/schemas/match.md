# `app/schemas/match.py` — Documentation

## 1. Why This File Is Used
`app/schemas/match.py` defines the Pydantic request and response models for **hybrid resume-to-job matching** and **RAG observability traces** (`/api/v1/matches`).

---

## 2. Schemas Defined
- **`MatchRequest`:** Takes `{ resume_id, job_id }` to initiate a match.
- **`MatchReportResponse`:** Combines deterministic scores (`overall_score`, `keyword_score`, `semantic_score`, `matched_skills`) with Gemini's grounded analysis (`summary`, `matched_items`, `missing_skills`, `bullet_rewrites`) plus `application_id` and `trace_id`.
- **`RetrievedChunkTrace` & `RagTraceResponse`:** Exposes the exact Qdrant chunks, cosine similarity scores, model name, and step latencies (`qdrant`, `llm`, `total`) stored in MongoDB `rag_traces`.

---

## 3. Impact
- **Separating `keyword_score` and `semantic_score` in the response:** Makes match scores transparent and debuggable rather than an opaque black-box LLM guess.
