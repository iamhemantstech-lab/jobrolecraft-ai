# `app/rag/jd_parser.py` — Documentation

## 1. Why This File Is Used
`app/rag/jd_parser.py` extracts structured requirements (`must_have_skills`, `nice_to_have_skills`, `responsibilities`) from raw job description text using Gemini, and turns each requirement into a clean chunk for Qdrant's `job_chunks` collection.

---

## 2. Key Functions
- **`parse_jd_with_llm(title, company, raw_description)`:** Calls `get_structured_llm(ParsedJDSchema)` to extract concise skills and responsibilities.
- **`build_jd_chunks(parsed)`:** Produces requirement-level chunks labeled by `requirement_type` (`"must_have"`, `"nice_to_have"`, `"responsibility"`).

---

## 3. Use Cases in Detail
- **Job Ingestion (Step 7):** Feeds MongoDB `parsed_jds` (for exact skill overlap) and Qdrant `job_chunks` (for vector retrieval).
- **Requirement-by-Requirement Matching (Step 8):** Splitting each requirement separately ensures every must-have skill is checked individually against resume chunks.

---

## 4. Impact
- **Indexing the entire JD as one giant vector:** Blurs individual requirements together so missing skills get masked by unrelated sentences in the JD.
