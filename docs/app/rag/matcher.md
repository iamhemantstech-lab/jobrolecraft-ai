# `app/rag/matcher.py` — Documentation

## 1. Why This File Is Used
`app/rag/matcher.py` implements the **hybrid RAG matching engine**. Rather than asking an LLM to guess a score from raw text, it combines **exact skill keyword matching** with **Qdrant semantic vector search** (strictly isolated by `user_id` + `resume_id`) and records timing + chunk scores for observability.

---

## 2. How It Works
1. **Strict Qdrant Retrieval:** For every `must_have_skill`, `nice_to_have_skill`, and top responsibility in the JD, embeds the requirement (`embed_query`) and calls `qdrant_client.query_points` with a mandatory `Filter` (`user_id == ... AND resume_id == ...`).
2. **Exact Keyword Overlap (`_compute_keyword_signals`):** Checks `parsed_resumes.skills` and retrieved resume text using boundary-aware regex (`(?<![a-z0-9])...`), weighting `must_have` (75%) and `nice_to_have` (25%).
3. **Deterministic Hybrid Score:** Combines `0.55 * keyword_score + 0.45 * semantic_score` so scores are consistent and repeatable.
4. **Grounded Gemini Analysis:** Passes only the retrieved Qdrant chunks + skill signals to `get_structured_llm(MatchAnalysisLLMOutput)` to produce cited evidence and non-fabricated bullet rewrites.
5. **Observability Trace:** Captures `qdrant`, `llm`, and `total` latencies in milliseconds plus every retrieved chunk and similarity score.

---

## 3. Impact
- **Omitting `user_id` or `resume_id` filter in Qdrant:** Would match against other users' or other versions' resumes.
- **Relying purely on LLM-invented scores without deterministic math:** Causes the same resume+JD pair to jump unpredictably between 65% and 88% across runs.
