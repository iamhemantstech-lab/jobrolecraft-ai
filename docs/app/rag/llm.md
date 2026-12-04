# `app/rag/llm.py` — Documentation

## 1. Why This File Is Used
`app/rag/llm.py` provides a **single swappable LLM factory** (`get_llm` and `get_structured_llm`) powered by LangChain. Instead of importing Google Gemini directly inside every router or parser, the rest of the application calls `get_llm()` / `get_structured_llm()`, making it effortless to switch providers (e.g., Gemini → Ollama or Groq) later via `.env`.

---

## 2. Key Functions
- **`get_llm(temperature: float = 0.2)`:**
  - Checks `settings.LLM_PROVIDER` (currently `"gemini"`).
  - Validates that `settings.GEMINI_API_KEY` is configured and returns `ChatGoogleGenerativeAI` using `settings.GEMINI_MODEL`.
- **`get_structured_llm(schema: type[BaseModel], temperature: float = 0.0)`:**
  - Wraps the LLM with `.with_structured_output(schema)` so Gemini returns a validated Pydantic instance (`ParsedResumeSchema`, `ParsedJDSchema`, `MatchAnalysisLLMOutput`, `InterviewEvaluationOutput`).
  - Defaults `temperature=0.0` for deterministic, consistent extraction and scoring.

---

## 3. Use Cases in Detail
- **Resume & JD Extraction (Steps 6–7):** Calls `get_structured_llm(ParsedResumeSchema)` / `get_structured_llm(ParsedJDSchema)`.
- **Hybrid RAG Matching (Step 8):** Calls `get_structured_llm(MatchAnalysisLLMOutput)` with retrieved Qdrant resume chunks.
- **Mock Interviewer (Step 10):** Uses `get_structured_llm(InterviewQuestionOutput)` and `get_structured_llm(InterviewEvaluationOutput)` (slightly higher temperature like `0.3` can be used for natural questions).

---

## 4. Impact
- **Hardcoding `ChatGoogleGenerativeAI` in every service:** Locks your whole codebase to one vendor; swapping to local Ollama would require editing every RAG module.
- **Skipping `GEMINI_API_KEY` validation:** Causes cryptic HTTP 400/403 authentication errors deep inside background tasks instead of an explicit `ValueError`.
- **High `temperature` during JSON extraction:** Increases randomness and reduces consistency of match scores and extracted skill names.
