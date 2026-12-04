# `app/schemas/interview.py` — Documentation

## 1. Why This File Is Used
`app/schemas/interview.py` defines Pydantic contracts for starting mock interviews, submitting answers, and returning multi-turn Q&A transcripts (`/api/v1/interviews`).

---

## 2. Schemas Defined
- **`InterviewStartRequest`:** Takes `application_id` and `num_questions` (`1–10`, default `3`).
- **`InterviewAnswerRequest`:** Validates candidate answer length (`5–5000` chars).
- **`InterviewTurn`:** Represents one Q&A turn (`turn_number`, `question`, `focus_area`, `user_answer`, `score`, `feedback`, `strengths`, `improvements`, `referenced_chunks`).
- **`InterviewSessionResponse`:** Returns MySQL session metadata (`session_id`, `status`, `avg_answer_score`) merged with MongoDB `turns` and `current_question`.
