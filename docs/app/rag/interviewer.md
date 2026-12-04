# `app/rag/interviewer.py` — Documentation

## 1. Why This File Is Used
`app/rag/interviewer.py` powers the **resume-grounded mock interviewer**. Instead of generic textbook questions, it retrieves chunks from Qdrant (`resume_chunks` filtered by `user_id` + `resume_id`) so every question and evaluation references the candidate's real projects and target JD gaps.

---

## 2. Key Functions
- **`_retrieve_resume_context`:** Queries Qdrant `resume_chunks` with strict `user_id` + `resume_id` filter and records timing + chunk scores for `rag_traces`.
- **`generate_opening_question`:** Generates Question #1 using retrieved resume chunks, match summary, and `missing_skills`.
- **`evaluate_answer_and_next`:** Evaluates the candidate's answer (`score 1–10`, `feedback`, `strengths`, `improvements`) and generates a non-repeating follow-up question unless `is_final_turn` is `True`.

---

## 3. Impact
- **Without `previous_questions` and `is_final_turn` guards:** The interviewer could repeat earlier questions or fail to terminate cleanly at `num_questions`.
