# `app/schemas/rag.py` — Documentation

## 1. Why This File Is Used
`app/schemas/rag.py` defines **strict Pydantic contracts** used in two places:
1. **LangChain Structured Output (`llm.with_structured_output(Schema)`):** Forces Gemini to return predictable, typed JSON objects instead of free-form prose that breaks downstream parsing.
2. **MongoDB Document Consistency:** Guarantees that documents saved into `parsed_resumes`, `parsed_jds`, `match_reports`, and `interview_transcripts` always follow a clean, predictable structure.

---

## 2. Schemas Defined
- **Resume Parsing:** `ParsedResumeSchema` (composed of `ExperienceItem`, `ProjectItem`, `EducationItem`, `skills`, `certifications`).
- **JD Parsing:** `ParsedJDSchema` (`must_have_skills`, `nice_to_have_skills`, `responsibilities`).
- **Match Report:** `MatchAnalysisLLMOutput` (composed of `MatchedEvidence` with `0.0–1.0` similarity score, `missing_skills`, and `BulletRewrite` suggestions).
- **Mock Interview:** `InterviewQuestionOutput` (`question`, `focus_area`) and `InterviewEvaluationOutput` (`score` 1–10, `feedback`, `strengths`, `improvements`, `next_question`).

---

## 3. Use Cases in Detail
- **Field Descriptions as Prompt Guidance:** LangChain sends every `Field(..., description="...")` to Gemini as part of the JSON schema, dramatically improving extraction accuracy without brittle regex parsing.
- **Anti-Hallucination Guardrails:** `MatchedEvidence` requires explicit `resume_evidence` grounded in retrieved chunks, and `BulletRewrite` explicitly forbids inventing fake experience.
- **Validation Bounds:** `ge=0.0, le=1.0` and `ge=1.0, le=10.0` prevent out-of-range AI scores from entering MongoDB or MySQL.

---

## 4. Impact
- **Asking an LLM for "raw JSON" in a prompt without `with_structured_output`:** Frequently returns markdown fences (` ```json `), missing keys, or string numbers that crash API handlers.
- **Using mutable `= []` instead of `Field(default_factory=list)`:** Causes shared-list bugs in Python across model instances.
