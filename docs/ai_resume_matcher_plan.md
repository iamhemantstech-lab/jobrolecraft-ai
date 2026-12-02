# AI Resume-to-Job Matcher & Interview Coach — Step-by-Step Build Plan & Flow

> **Reference:** Based on [ai_resume_matcher_blueprint.md](file:///c:/Users/ADMIN/Documents/hemant-python/JobRoleCraft%20AI/docs/ai_resume_matcher_blueprint.md)  
> **Scope:** Sequential build plan, execution order, and runtime flows only (no implementation code).

---

## 1. High-Level Build Order (Phase Flow)

Follow this exact sequence so every layer is tested before the next layer depends on it:

```mermaid
flowchart LR
    S0["Step 0\nPrerequisites &\nFree Tool Setup"] --> S1["Step 1\nProject Skeleton &\nDocker Compose"]
    S1 --> S2["Step 2\nDB Clients &\n/health Check"]
    S2 --> S3["Step 3\nMySQL Models &\nAlembic Migrations"]
    S3 --> S4["Step 4\nJWT Auth &\nUser Guard"]
    S4 --> S5["Step 5\nLocal Embeddings &\nSwappable LLM"]
    S5 --> S6["Step 6\nAsync Resume\nIngestion Flow"]
    S6 --> S7["Step 7\nJob Description\nIngestion Flow"]
    S7 --> S8["Step 8\nHybrid RAG Match &\nTrace Logging"]
    S8 --> S9["Step 9\nApplications &\nSQL Analytics"]
    S9 --> S10["Step 10\nMock Interview\nCoach Flow"]
    S10 --> S11["Step 11\nTests, Cold-Start\n& README Polish"]
```

---

## 2. Step-by-Step Execution Plan

### Step 0: Prerequisites & Free Tooling Decisions
- **Goal:** Prepare your local environment with \$0 cost before writing project files.
- **Tasks:**
  1. Verify Docker Desktop and Docker Compose work locally.
  2. Choose your free LLM mode:
     - **Offline:** Install Ollama locally and pull a lightweight model (e.g., `llama3.2` or `qwen2.5`).
     - **Cloud Free Tier (optional if RAM < 16 GB):** Create a free API key on Groq or Google AI Studio.
  3. Confirm local embedding model choice (`BAAI/bge-small-en-v1.5`, 384 dimensions).
  4. List all required environment variables (`MYSQL_*`, `MONGO_URI`, `QDRANT_URL`, `JWT_SECRET`, `LLM_PROVIDER`, `LLM_API_KEY`).
- **Done when:** Local tools are installed and `.env.example` keys are finalized.

---

### Step 1: Project Skeleton & Docker Infrastructure
- **Goal:** Establish the folder layout and boot all containers together cleanly.
- **Tasks:**
  1. Create the repository structure (`app/`, `alembic/`, `tests/`, `Dockerfile`, `docker-compose.yml`, `.env`, `.gitignore`, `requirements.txt`).
  2. Define 4 services in `docker-compose.yml`: `api` (FastAPI), `mysql` (`mysql:8.0`), `mongo` (`mongo:7`), and `qdrant` (`qdrant/qdrant`).
  3. Add Docker healthchecks for databases and persistent named volumes so data survives container restarts.
  4. Set up `config.py` using Pydantic `BaseSettings` to load `.env`.
- **Done when:** `docker compose up --build` starts `api`, `mysql`, `mongo`, and `qdrant` with zero container crashes.

---

### Step 2: Database Connections & Multi-DB `/health` Check
- **Goal:** Verify FastAPI can talk to all 3 databases on startup.
- **Tasks:**
  1. Create MySQL connection setup (`engine`, `SessionLocal`, `Base`, `get_db`).
  2. Create MongoDB client setup and database/collection accessors.
  3. Create Qdrant client setup and startup initialization to ensure `resume_chunks` and `job_chunks` collections exist (384 dims, Cosine distance).
  4. Build `GET /health` to ping **MySQL**, **MongoDB**, and **Qdrant** and return per-service status.
- **Done when:** Calling `GET /health` returns `"ok"` for all 3 databases.

---

### Step 3: MySQL Schema Design & Alembic Migrations
- **Goal:** Version-control your relational schema (no `create_all()`).
- **Tasks:**
  1. Initialize Alembic and connect it to `config.py`'s `DATABASE_URL` and `Base.metadata`.
  2. Define MySQL ORM models: `User`, `RefreshToken`, `ResumeMeta`, `JobPosting`, `Application`, `InterviewSession`.
  3. Generate the initial Alembic migration and run `alembic upgrade head`.
  4. Verify all tables, foreign keys, and indexes exist inside MySQL.
- **Done when:** Running `alembic upgrade head` on an empty MySQL database creates all 6 tables cleanly.

---

### Step 4: Authentication & Protected Route Guard
- **Goal:** Secure the API so every user only accesses their own data.
- **Tasks:**
  1. Set up password hashing (`pwdlib` / Argon2) and JWT access + refresh token utilities.
  2. Build `get_current_user` dependency to validate Bearer tokens and active user status.
  3. Build `/api/v1/auth` routes: `/register`, `/login`, `/refresh`, `/logout`.
  4. Build `GET /api/v1/user/me` to test protected access.
- **Done when:** You can register, log in, refresh tokens, log out, and access `/user/me` (and unauthenticated calls return `401`).

---

### Step 5: Embeddings & Swappable LLM Layer
- **Goal:** Isolate AI providers behind clean adapters so the rest of the app never cares which free LLM you use.
- **Tasks:**
  1. Set up the local embedding loader (`BAAI/bge-small-en-v1.5`) as a singleton initialized once at app startup.
  2. Set up the LangChain LLM factory driven by `.env` (`ollama` | `groq` | `gemini`).
  3. Define Pydantic output schemas for structured LLM responses (parsed resume, parsed JD, match report, interview evaluation).
  4. Run a quick smoke check confirming embeddings return 384-dim vectors and the LLM returns valid structured JSON.
- **Done when:** Both embedding generation and structured LLM output work reliably in isolation.

---

### Step 6: Async Resume Ingestion Flow
- **Goal:** Upload a resume without blocking the HTTP request, and safely coordinate MySQL + MongoDB + Qdrant.
- **Tasks:**
  1. Build `POST /api/v1/resumes/upload` to validate file type/size, save file, create a MySQL `resumes_meta` row (`status="processing"`), schedule background work, and return **`202 Accepted`**.
  2. Plan the background worker flow: extract text → parse structured JSON → save to MongoDB (`parsed_resumes`) → chunk by section → embed & upsert to Qdrant (`resume_chunks` with `user_id` & `resume_id` payload) → set MySQL `status="ready"` (or `"failed"` with `error_message`).
  3. Build `GET /api/v1/resumes`, `GET /api/v1/resumes/{id}` (combines MySQL status + MongoDB parsed data), `POST /api/v1/resumes/{id}/reprocess`, and `DELETE /api/v1/resumes/{id}` (cleans up all 3 stores).
- **Done when:** Uploading a PDF returns `202` immediately, transitions `processing → ready`, and vectors appear in Qdrant scoped by `user_id`.

---

### Step 7: Job Description (JD) Ingestion Flow
- **Goal:** Store and index target job postings for matching.
- **Tasks:**
  1. Build `POST /api/v1/jobs` to save job metadata in MySQL (`job_postings`), extract `must_have` / `nice_to_have` / `responsibilities` into MongoDB (`parsed_jds`), and index requirements into Qdrant (`job_chunks` with `user_id` & `job_id`).
  2. Build `GET /api/v1/jobs` and `GET /api/v1/jobs/{id}` (owned by `current_user`).
  3. Build `DELETE /api/v1/jobs/{id}` to clean up MySQL, MongoDB, and Qdrant.
- **Done when:** A pasted JD is parsed into structured requirements and searchable in Qdrant.

---

### Step 8: Hybrid RAG Matching & Trace Observability Flow
- **Goal:** Match a specific resume to a specific JD using grounded evidence and log every AI step.
- **Tasks:**
  1. Build `POST /api/v1/matches` taking `{ resume_id, job_id }` (verify both belong to `current_user` and resume is `"ready"`).
  2. Plan the matching flow:
     - Query Qdrant `resume_chunks` with **strict filter** (`user_id` + `resume_id`) for each JD requirement.
     - Compute exact skill keyword overlap between `parsed_jds` and `parsed_resumes`.
     - Combine signals into a base score + call LangChain structured output with retrieved chunks to produce evidence citations, missing skills, and bullet rewrites.
     - Save detailed report to MongoDB (`match_reports`), save `rag_traces` (chunks, scores, latencies), and link/update score in MySQL.
  3. Build `GET /api/v1/matches/{id}` and `GET /api/v1/matches/{id}/trace`.
- **Done when:** Matching produces a repeatable score with real resume citations and a full MongoDB trace log.

---

### Step 9: Application Pipeline & SQL Analytics
- **Goal:** Showcase relational tracking and real SQL querying beyond basic CRUD.
- **Tasks:**
  1. Build `/api/v1/applications` endpoints (`POST /`, `GET /`, `PATCH /{id}`) to move a matched job across stages (`saved → applied → interview → offer → rejected`).
  2. Build `GET /api/v1/analytics/summary` using SQL aggregations (`JOIN`, `GROUP BY`, `CASE WHEN`) to return total applications, count per stage, conversion rates, and average match score.
- **Done when:** Updating application statuses dynamically updates the SQL funnel analytics response.

---

### Step 10: Resume-Grounded Mock Interview Coach Flow
- **Goal:** Turn match insights into an interactive, multi-turn mock interview.
- **Tasks:**
  1. Build `POST /api/v1/interviews/start` (`{ application_id }`): creates `interview_sessions` row in MySQL, initializes `interview_transcripts` in MongoDB, retrieves relevant project/gap context, and returns Question #1.
  2. Build `POST /api/v1/interviews/{session_id}/answer`: evaluates the candidate's answer, assigns a score (`1–10`) + feedback, appends to MongoDB transcript, logs `rag_traces`, and returns the next tailored question (or completes session after N questions and updates `avg_answer_score` in MySQL).
  3. Build `GET /api/v1/interviews/{session_id}` to review the full Q&A transcript and scores.
- **Done when:** You can complete a multi-turn interview session and inspect both the MongoDB transcript and MySQL average score.

---

### Step 11: Testing, Cold-Start Verification & Portfolio Polish
- **Goal:** Make the repository recruiter- and interviewer-ready.
- **Tasks:**
  1. Write `pytest` tests for auth, user isolation, status state transitions, matching (with mocked LLM responses so tests run fast & offline), and SQL analytics.
  2. Wipe Docker volumes (`docker compose down -v`) and run a clean cold-start test (`docker compose up --build` + `alembic upgrade head` + full API smoke walkthrough).
  3. Write a crisp `README.md` with architecture diagram, why-3-databases table, `.env` setup instructions, and sample curl/Swagger flows.
- **Done when:** Anyone can clone the repo, run `docker compose up --build`, and verify every endpoint cleanly.

---

## 3. End-to-End Runtime Flows

### Flow A: Async Resume Upload (`POST /api/v1/resumes/upload`)
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as FastAPI Router
    participant MySQL as MySQL (resumes_meta)
    participant BG as Background Task
    participant Mongo as MongoDB (parsed_resumes)
    participant Qdrant as Qdrant (resume_chunks)

    User->>API: Upload PDF + JWT
    API->>MySQL: Insert row (status="processing")
    API-->>User: 202 Accepted (resume_id, status="processing")

    API->>BG: Trigger background ingestion
    BG->>BG: Extract PDF text + LangChain structured parse
    BG->>Mongo: Save parsed JSON document
    BG->>BG: Section chunking + BGE local embeddings
    BG->>Qdrant: Upsert vectors + payload {user_id, resume_id, section}
    alt All steps succeed
        BG->>MySQL: Update status="ready", mongo_doc_id
    else Any step fails
        BG->>MySQL: Update status="failed", error_message
    end
```

---

### Flow B: Hybrid Match & RAG Trace (`POST /api/v1/matches`)
```mermaid
flowchart TD
    Req["1. POST /matches {resume_id, job_id}"] --> Guard["2. Verify JWT + Ownership + Resume is 'ready'"]
    Guard --> Fetch["3. Fetch parsed_resumes & parsed_jds from MongoDB"]
    Fetch --> Vector["4. Query Qdrant resume_chunks\n(Filter: user_id AND resume_id)"]
    Fetch --> Keyword["5. Compute exact skill keyword overlap"]
    Vector --> Combine["6. Combine semantic + keyword signals\ninto base score"]
    Keyword --> Combine
    Combine --> LLM["7. LangChain Structured Output\n(Citations, Missing Skills, Rewrites)"]
    LLM --> SaveReport["8. Save detailed report -> MongoDB (match_reports)"]
    LLM --> SaveTrace["9. Save chunks, scores, latency -> MongoDB (rag_traces)"]
    LLM --> SaveScore["10. Save match_score -> MySQL (applications)"]
    SaveReport --> Resp["11. Return MatchReport JSON"]
```

---

### Flow C: Mock Interview Loop (`/interviews/start` → `/answer`)
```mermaid
flowchart LR
    Start["POST /interviews/start\n(application_id)"] --> LoadCtx["Load Match Report (MongoDB)\n+ Project Chunks (Qdrant)"]
    LoadCtx --> CreateSess["Create Session (MySQL)\n+ Transcript (MongoDB)"]
    CreateSess --> Q1["Return Question #1"]
    Q1 --> Ans["POST /interviews/{id}/answer"]
    Ans --> Eval["LLM Evaluates Answer\n(Score 1-10 + Feedback)"]
    Eval --> Append["Append Turn to MongoDB\n+ Log rag_traces"]
    Append --> Check{"More questions\nremaining?"}
    Check -->|Yes| NextQ["Generate & Return Next Question"]
    NextQ --> Ans
    Check -->|No| Finish["Mark Session 'completed'\nUpdate avg_answer_score (MySQL)"]
```
