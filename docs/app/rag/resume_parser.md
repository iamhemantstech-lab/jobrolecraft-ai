# `app/rag/resume_parser.py` — Documentation

## 1. Why This File Is Used
`app/rag/resume_parser.py` turns an uploaded raw `.pdf` or `.txt` resume file into **two clean formats**:
1. A structured **`ParsedResumeSchema` JSON** document for MongoDB (`parsed_resumes`).
2. **Section-aware semantic chunks** for Qdrant (`resume_chunks`), keeping each project, experience role, and skill group intact instead of slicing sentences mid-thought.

---

## 2. Key Functions
- **`extract_text_from_file(file_path)`:** Reads text page-by-page using `pypdf.PdfReader` (for `.pdf`) or UTF-8 read (for `.txt`), raising `ValueError` on unsupported extensions or scanned/empty PDFs.
- **`parse_resume_with_llm(raw_text)`:** Calls `get_structured_llm(ParsedResumeSchema)` with an anti-hallucination prompt so Gemini extracts only facts present in the resume.
- **`build_resume_chunks(parsed)`:** Converts structured sections (`summary`, `skills`, each `experience`, each `project`, `education`, `certifications`) into labeled `{"section": ..., "text": ...}` chunks.

---

## 3. Use Cases in Detail
- **Background Ingestion Worker (Step 6):** Runs all three functions sequentially before saving to MongoDB and Qdrant.
- **Better Retrieval Quality:** Keeping `[Project - Name [Tech: ...]: bullets]` in one vector chunk prevents splitting a project's tech stack from its achievements during RAG retrieval.

---

## 4. Impact
- **Blind character-count splitting instead of section-aware chunking:** Separates project titles from their bullets or tech stacks, degrading Qdrant match accuracy.
- **Not raising on empty extracted text:** Scanned image-only PDFs would silently index 0 chunks and always return a 0% match score without telling the user why.
