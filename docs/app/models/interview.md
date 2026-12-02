# `app/models/interview.py` — Documentation

## 1. Why This File Is Used
Defines the **`interview_sessions`** table in MySQL (`InterviewSession`). It tracks mock interview sessions tied to a specific job `Application`, storing the session status (`active` | `completed`), overall `avg_answer_score`, and reference (`mongo_transcript_id`) to the full multi-turn Q&A transcript in MongoDB.

---

## 2. Columns & Constraints
- `id`: Primary key (`Integer`, indexed).
- `user_id`: Foreign key → `users.id` (`ondelete="CASCADE"`, indexed).
- `application_id`: Foreign key → `applications.id` (`ondelete="CASCADE"`, indexed).
- `mongo_transcript_id`: String `_id` pointing to MongoDB `interview_transcripts` (nullable).
- `avg_answer_score`: Average score across evaluated answers (`Float`, nullable).
- `status`: Session state (`active` or `completed`), defaults to `"active"`.
- `created_at`: UTC timestamp (`DateTime`).

---

## 3. Use Cases in Detail
- **Starting a Mock Interview (`POST /interviews/start`):** Creates an `"active"` session linked to an `application_id` and creates the corresponding MongoDB transcript document.
- **Completing & Scoring (`POST /interviews/{id}/answer`):** Once all questions are answered, marks `status="completed"` and writes `avg_answer_score` into MySQL for quick dashboard summaries.

---

## 4. Impact
- **Without separating MySQL session metadata from MongoDB transcripts:** Every analytics query for average interview scores would have to pull and loop through nested Q&A arrays across MongoDB documents.
- **Without `application_id` link:** The mock interviewer wouldn't know which resume + job match report to ground its questions in.
