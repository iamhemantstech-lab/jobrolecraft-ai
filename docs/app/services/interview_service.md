# `app/services/interview_service.py` — Documentation

## 1. Why This File Is Used
`app/services/interview_service.py` coordinates mock interview state across **MySQL (`interview_sessions`)**, **MongoDB (`interview_transcripts`, `rag_traces`, `match_reports`)**, and **Qdrant (`resume_chunks`)**.

---

## 2. Key Functions
- **`start_interview_session`:** Loads `Application` + `JobPosting` + optional `match_reports`, generates Question #1 via RAG, saves the transcript in MongoDB, creates `InterviewSession` (`status="active"`) in MySQL, and logs `rag_traces`.
- **`submit_interview_answer`:** Evaluates the open turn via `evaluate_answer_and_next`, updates `turns[]` in MongoDB, logs `rag_traces`, and either appends the next question or marks the session `"completed"` with `avg_answer_score` in MySQL.
- **`get_interview_session`:** Merges MySQL session metadata with the full MongoDB transcript.

---

## 3. Impact
- **Storing full transcripts in MySQL instead of MongoDB:** Would require extra turn tables and JOINs for every conversation turn, whereas MongoDB updates `turns[]` cleanly and MySQL keeps lightweight `avg_answer_score` for analytics.
