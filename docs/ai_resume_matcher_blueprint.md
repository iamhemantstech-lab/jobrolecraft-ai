# AI Resume-to-Job Matcher & Interview Coach — Project Blueprint

> **Goal:** Build a production-style, **100% free** AI backend project that showcases **Python, FastAPI, SQL/MySQL, MongoDB, Qdrant (Vector DB), LangChain, RAG, and Docker** with clear architectural boundaries and zero paid APIs.

---

## 1. Project Concept, Aim & Problems It Solves

### Project Concept
**CareerPulse AI** is an AI-powered career intelligence and interview preparation backend built with **RAG (Retrieval-Augmented Generation)** and a **polyglot database architecture** (MySQL + MongoDB + Qdrant).  
Instead of treating a resume and a job description as plain text blobs, the system breaks both into structured components and semantic vectors—then acts like a data-driven technical recruiter and interview coach that grounds every score, skill gap, rewrite, and mock interview question in **real evidence retrieved from the user's own resume**.

### Project Aim
- **Product Aim:** Give job seekers an end-to-end workspace to evaluate how well their resume matches a target role, identify exact skill/experience gaps, practice realistic role-specific mock interviews, and track their application funnel with measurable analytics.
- **Engineering Aim:** Build a production-grade, **100% free** backend system demonstrating clean FastAPI architecture, polyglot persistence (SQL + NoSQL + Vector DB), secure multi-user RAG, async background ingestion, AI observability, and one-command Docker deployment.

### Problems It Solves
1. **"Black-Box" Resume Rejections:**
   - *Problem:* Candidates apply with the same resume to dozens of jobs without knowing which requirements they match or miss.
   - *Solution:* Hybrid matching (semantic Qdrant vector search + exact skill keyword checks) outputs a transparent **0–100 Match Score** with exact **matched evidence** and **missing skills**.
2. **Generic, Hallucinated AI Advice:**
   - *Problem:* Pasting a resume into a regular chatbot often produces generic fluff or invents skills the candidate doesn't actually have.
   - *Solution:* Grounded RAG retrieves the user's real resume chunks from Qdrant and enforces strict Pydantic output schemas with citations—no ungrounded claims.
3. **Unfocused Interview Preparation:**
   - *Problem:* Standard interview prep lists don't reflect the intersection of *your* specific projects and *this company's* specific job requirements.
   - *Solution:* The Mock Interviewer combines retrieved resume project bullets with JD gaps to ask targeted questions, score answers, and save full feedback transcripts.
4. **Disconnected Job Search Tracking:**
   - *Problem:* Job seekers track applications in messy spreadsheets separately from resume tailoring and interview notes.
   - *Solution:* Links resumes, job postings, match scores, interview scores, and application stages (`saved → applied → interview → offer`) in MySQL to power real SQL funnel analytics.

### Core 5-Step User Journey
1. **Authenticate:** User registers and logs in via JWT Access + Refresh tokens.
2. **Upload Resume (Async):** User uploads a PDF/TXT resume → system parses it into structured JSON, splits it into semantic sections, and indexes vectors in Qdrant in the background (`202 Accepted`).
3. **Add Target Job Description (JD):** User submits a JD → system extracts `must_have` and `nice_to_have` requirements and indexes them in Qdrant.
4. **Run Hybrid RAG Match & Gap Analysis:** System compares JD requirements against the user's resume chunks in Qdrant + exact keyword overlap → returns a **Match Score (0–100)**, **Matched Evidence (with citations)**, **Missing Skills**, and **Bullet Rewrite Suggestions**.
5. **Mock Interview & Pipeline Tracking:**
   - User runs a **Resume-Grounded Mock Interview** targeting their real projects and skill gaps.
   - User tracks applications (`saved → applied → interview → offer → rejected`) and views SQL funnel analytics.

---

## 2. 100% Free Tech Stack

| Layer | Tool / Library | Cost |
| :--- | :--- | :--- |
| **Language & API** | Python 3.12+, FastAPI, Pydantic v2, Uvicorn | Free / Open Source |
| **Relational DB & Migrations** | MySQL 8 (`mysql:8.0`), SQLAlchemy, Alembic | Free / Open Source |
| **NoSQL DB** | MongoDB 7 (`mongo:7`), PyMongo / Motor | Free / Open Source |
| **Vector DB** | Qdrant (`qdrant/qdrant`), `qdrant-client` | Free / Open Source |
| **RAG & Embeddings** | LangChain, `sentence-transformers` (`BAAI/bge-small-en-v1.5`, 384-dim, local CPU) | Free / Local |
| **LLM Provider (Swappable)** | **Ollama** (`llama3.2` / `qwen2.5`, 100% offline) *or* **Groq / Google Gemini Free Tier** | \$0 |
| **PDF Parsing** | `pypdf` or `pymupdf` | Free / Open Source |
| **Containerization & Testing** | Docker, Docker Compose, `pytest` | Free / Open Source |

---

## 3. System Architecture (Polyglot Persistence)

```mermaid
flowchart TD
    Client["Client (Swagger / Postman / Frontend)"] --> API["FastAPI Backend (JWT Auth, Pydantic, BackgroundTasks)"]

    API --> MySQL[("MySQL 8\nUsers, Tokens, Resumes Meta,\nJobs, Applications, SQL Analytics")]
    API --> Mongo[("MongoDB 7\nParsed Resumes, Parsed JDs,\nMatch Reports, Interview Transcripts,\nRAG Trace Logs")]
    API --> Qdrant[("Qdrant Vector DB\nresume_chunks & job_chunks\n+ strict user_id payload filter")]
    API --> LLM["LangChain + Free LLM\n(Ollama local / Groq / Gemini)\n+ Local BGE Embeddings"]
```

### Why 3 Databases? (Interview Defense)
- **MySQL (SQL):** Source of truth for relational/ACID data—user accounts, ownership, ingestion status (`processing → ready | failed`), application pipeline, and SQL analytics (`JOIN`, `GROUP BY`).
- **MongoDB (NoSQL):** Stores variable-schema parsed resumes/JDs (different sections per document) and nested, append-heavy interview transcripts + RAG observability trace logs.
- **Qdrant (Vector DB):** High-speed cosine similarity search with metadata payload filtering (`user_id` isolation).

---

## 4. Data Design

### A. MySQL Tables (Managed via Alembic)
1. **`users`**: `id`, `name`, `email` (unique, indexed), `password` (Argon2 hash), `is_active`, `created_at`
2. **`refresh_tokens`**: `id`, `user_id` (FK → `users.id`), `token`, `expires_at`, `is_revoked`, `created_at`
3. **`resumes_meta`**: `id`, `user_id` (FK), `file_name`, `mongo_doc_id`, `status` (`processing` | `parsed` | `ready` | `failed`), `error_message`, `created_at`
4. **`job_postings`**: `id`, `user_id` (FK), `title`, `company`, `experience_level`, `mongo_doc_id`, `created_at`
5. **`applications`**: `id`, `user_id` (FK), `job_id` (FK), `resume_id` (FK), `status` (`saved` | `applied` | `interview` | `offer` | `rejected`), `match_score`, `match_report_mongo_id`, `updated_at`
6. **`interview_sessions`**: `id`, `user_id` (FK), `application_id` (FK), `mongo_transcript_id`, `avg_answer_score`, `status` (`active` | `completed`), `created_at`

### B. MongoDB Collections
1. **`parsed_resumes`**: `{ _id, user_id, resume_id, summary, skills: [...], experience: [{ company, role, duration, bullets: [...] }], projects: [...], education: [...] }`
2. **`parsed_jds`**: `{ _id, user_id, job_id, must_have_skills: [...], nice_to_have_skills: [...], responsibilities: [...] }`
3. **`match_reports`**: `{ _id, user_id, resume_id, job_id, overall_score, matched_items: [{ requirement, resume_evidence, similarity }], missing_skills: [...], bullet_rewrites: [...] }`
4. **`interview_transcripts`**: `{ _id, session_id, user_id, messages: [{ role, question, user_answer, ai_feedback, score, referenced_chunks: [...], timestamp }] }`
5. **`rag_traces`**: `{ _id, user_id, pipeline_type, query_text, retrieved_chunks: [{ chunk_id, score, text }], latency_ms: { qdrant, llm, total }, model_name, created_at }`

### C. Qdrant Collections (`384` dims, Cosine distance)
1. **`resume_chunks`**:
   - Vector: embedding of a single resume section or bullet group
   - Payload: `{ "user_id": 42, "resume_id": 7, "section": "projects", "text": "..." }`
2. **`job_chunks`**:
   - Vector: embedding of a JD requirement or responsibility
   - Payload: `{ "user_id": 42, "job_id": 10, "requirement_type": "must_have", "text": "..." }`

---

## 5. Core AI / RAG Pipelines

### Pipeline 1: Async Resume Ingestion (`POST /api/v1/resumes/upload`)
1. Validate file (`PDF` / `TXT`, max size), save file, insert `resumes_meta` row in MySQL with `status="processing"`, and return **`202 Accepted`**.
2. FastAPI `BackgroundTasks` runs:
   - Extract text (`pypdf`).
   - Use LangChain (`with_structured_output`) to parse structured JSON → insert into MongoDB `parsed_resumes`.
   - Create section-aware chunks (keeping project/experience bullets intact).
   - Generate local embeddings (`BAAI/bge-small-en-v1.5`) and upsert into Qdrant `resume_chunks` with `{ user_id, resume_id, section }`.
   - Update MySQL `resumes_meta.status = "ready"` (or `"failed"` with `error_message` if any step throws).

### Pipeline 2: Hybrid Matching & Gap Analysis (`POST /api/v1/matches`)
1. **Semantic Retrieval (Qdrant):** Query `resume_chunks` for each JD requirement using a **mandatory payload filter**: `user_id == current_user.id AND resume_id == target_resume_id`.
2. **Exact Keyword Overlap:** Normalize technical skill tokens (`python`, `fastapi`, `mysql`, `docker`, `qdrant`) and compare JD skills vs `parsed_resumes.skills`.
3. **Deterministic Scoring + Grounded LLM Output:**
   - Compute weighted base score (e.g., 70% must-have coverage + 30% nice-to-have & semantic match).
   - Prompt LangChain with strict Pydantic output (`MatchReportSchema`) so every matched claim cites retrieved resume chunks and gaps include concrete rewrite suggestions.
4. Persist `match_score` in MySQL (`applications`), full report in MongoDB (`match_reports`), and debug trace in MongoDB (`rag_traces`).

### Pipeline 3: Resume-Grounded Mock Interviewer
1. **Start (`POST /api/v1/interviews/start`):** Uses the match report + Qdrant resume chunks to generate Question #1 targeting the user's real projects and JD gaps.
2. **Answer (`POST /api/v1/interviews/{session_id}/answer`):** Evaluates the user's response against JD expectations, scores (`1–10`), gives actionable feedback, appends the turn to MongoDB `interview_transcripts`, logs `rag_traces`, and asks the next follow-up question.

---

## 6. Complete API Endpoint Map (`/api/v1`)

- **Auth (`/auth`)**
  - `POST /register` — Create account
  - `POST /login` — Issue JWT access + refresh tokens
  - `POST /refresh` — Rotate/refresh access token
  - `POST /logout` — Revoke refresh token
- **Resumes (`/resumes`)**
  - `POST /upload` — Upload PDF/TXT (`202 Accepted`, background indexing)
  - `GET /` — List user's resumes & ingestion statuses
  - `GET /{resume_id}` — Status (MySQL) + parsed JSON (MongoDB)
  - `POST /{resume_id}/reprocess` — Retry failed ingestion
  - `DELETE /{resume_id}` — Delete from MySQL, MongoDB, and Qdrant
- **Jobs & Applications (`/jobs`, `/applications`)**
  - `POST /jobs` — Create JD, parse requirements, index `job_chunks`
  - `GET /jobs` / `GET /jobs/{job_id}`
  - `POST /applications` / `PATCH /applications/{id}` — Track stage (`saved → applied → interview → offer`)
- **Matching (`/matches`)**
  - `POST /` — Run hybrid RAG match (`{ resume_id, job_id }`)
  - `GET /{match_id}` — Get detailed gap report
  - `GET /{match_id}/trace` — View RAG observability trace (chunks, scores, latency)
- **Mock Interviews (`/interviews`)**
  - `POST /start` — Start interview session for an application
  - `POST /{session_id}/answer` — Submit answer & get AI score/feedback + next question
  - `GET /{session_id}` — Get full transcript & feedback
- **Analytics & Health (`/analytics`, `/health`)**
  - `GET /analytics/summary` — Real SQL query (`JOIN`, `GROUP BY`, conditional aggregation) for pipeline conversion & avg match scores
  - `GET /health` — Active connectivity ping to **MySQL**, **MongoDB**, and **Qdrant**

---

## 7. Suggested Project Structure

```text
ai-resume-job-matcher/
├── alembic/                  # MySQL schema migrations
├── alembic.ini
├── app/
│   ├── main.py               # FastAPI app, lifespan, router mounting, /health
│   ├── config.py             # Pydantic BaseSettings (.env)
│   ├── db/
│   │   ├── mysql.py          # SQLAlchemy engine, SessionLocal, Base, get_db
│   │   ├── mongo.py          # MongoDB client & collection helpers
│   │   └── qdrant.py         # Qdrant client & collection initialization
│   ├── models/               # SQLAlchemy ORM models (MySQL tables)
│   ├── schemas/              # Pydantic request/response & LLM structured output schemas
│   ├── dependencies/         # get_current_user (JWT guard)
│   ├── routers/              # auth, resumes, jobs, applications, matches, interviews, analytics
│   ├── services/             # Business logic separated from HTTP layer
│   ├── rag/
│   │   ├── embeddings.py     # Local HuggingFace BGE embedding loader
│   │   ├── llm.py            # Swappable LangChain LLM (Ollama / Groq / Gemini)
│   │   ├── parser.py         # PDF text extraction + structured resume/JD parsing
│   │   ├── matcher.py        # Hybrid Qdrant + keyword matching + trace logging
│   │   └── interviewer.py    # Grounded mock interview chain
│   └── utils/                # Password hashing, JWT helpers
├── tests/                    # pytest unit & integration tests (mocked LLM)
├── Dockerfile
├── docker-compose.yml        # FastAPI + MySQL + MongoDB + Qdrant (+ optional Ollama)
├── requirements.txt
└── README.md
```

---

## 8. 4-Phase Build Roadmap

- [ ] **Phase 1 — Foundation & Auth (Week 1):**
  Set up `docker-compose.yml` (`api`, `mysql`, `mongo`, `qdrant`), implement JWT auth + Alembic migrations, and build `/health` pinging all 3 databases.
- [ ] **Phase 2 — Async Ingestion & Vector Indexing (Week 2):**
  Build `POST /resumes/upload` with `BackgroundTasks`, PDF parsing, MongoDB `parsed_resumes`, Qdrant `resume_chunks` with strict `user_id` payload, and status state machine (`processing → ready | failed`).
- [ ] **Phase 3 — Hybrid RAG Match & SQL Analytics (Week 3):**
  Build `POST /jobs`, `POST /matches` (Qdrant + exact keyword overlap + Pydantic structured output + `rag_traces`), `applications` CRUD, and `GET /analytics/summary`.
- [ ] **Phase 4 — Mock Interviewer & Senior Polish (Week 4):**
  Build `/interviews` endpoints, write `pytest` tests (mocking LLM calls), add an architecture diagram to `README.md`, and verify `docker compose up --build` works from scratch.

---

## 9. Standout Features for Interviews

1. **Multi-user isolation in Qdrant:** Mandatory `user_id` filter on every vector search.
2. **State machine across polyglot DBs:** Clean `processing → ready | failed` tracking in MySQL + retry endpoint so partial failures don't corrupt state.
3. **AI Observability (`rag_traces`):** Stored chunk IDs, cosine scores, and step-by-step latencies in MongoDB.
4. **Hybrid Matching:** Semantic vectors + exact keyword matching + cited evidence (reduces hallucinations).
5. **Real SQL + Migrations:** Alembic instead of `create_all()`, plus analytical `JOIN` / `GROUP BY` queries.
