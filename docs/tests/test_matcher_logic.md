# `tests/test_matcher_logic.py` — Documentation

## 1. Why This File Is Used
`tests/test_matcher_logic.py` unit-tests the hybrid RAG matcher with mocked Qdrant and Gemini calls—verifying word-boundary skill matching (`"Go"` doesn't false-match `"MongoDB"`), deterministic hybrid scoring, and strict Qdrant `user_id` + `resume_id` payload filter enforcement.
