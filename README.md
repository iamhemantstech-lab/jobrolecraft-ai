# JobRoleCraft AI

> **AI Resume-to-Job Matcher & Interview Coach** — A production-style, **100% free** backend built with **Python, FastAPI, MySQL, MongoDB, Qdrant, LangChain, RAG, and Docker**.

---

## Architecture Overview

```mermaid
flowchart LR
    Client["Client / Swagger UI"] --> API["FastAPI Backend\n(JWT Auth, BackgroundTasks, Pydantic)"]
    API --> MySQL[("MySQL 8\nUsers, Tokens, Resumes Meta,\nJobs, Applications, SQL Analytics")]
    API --> Mongo[("MongoDB 7\nParsed Resumes, Parsed JDs,\nMatch Reports, Transcripts, RAG Traces")]
    API --> Qdrant[("Qdrant Vector DB\nresume_chunks & job_chunks\n(384d Cosine + user_id Filter)")]
    API --> AI["LangChain + Gemini Free Tier\n+ Local FastEmbed (BGE-Small)"]
```

### Why 3 Databases?
| Database | Responsibility | Why It Fits |
| :--- | :--- | :--- |
| **MySQL 8** | Users, refresh tokens, ingestion status (`processing → ready \| failed`), job headers, application funnel, interview scores | Relational integrity (`ForeignKey` + `ON DELETE CASCADE`), ACID state tracking, and SQL aggregations (`JOIN`, `GROUP BY`, `CASE WHEN`) |
| **MongoDB 7** | Parsed resumes, parsed JDs, detailed match reports, multi-turn interview transcripts, and `rag_traces` | Handles variable-shape resume JSON and append-heavy nested conversation/observability documents |
| **Qdrant** | `resume_chunks` & `job_chunks` (`384`-dim Cosine vectors) | Fast semantic retrieval with strict `user_id` + `resume_id` payload isolation |

---

## Key Engineering Highlights
- **JWT Auth + Token Rotation:** Argon2 password hashing (`pwdlib`), `access` vs `refresh` token type enforcement, `jti` uniqueness, and MySQL-backed logout revocation.
- **Non-Blocking Async Ingestion (`202 Accepted`):** Uploads return immediately while `BackgroundTasks` parses PDF/TXT resumes with Gemini, stores JSON in MongoDB, embeds locally with `fastembed` (`BAAI/bge-small-en-v1.5`), and upserts vectors to Qdrant.
- **Hybrid RAG Matching:** Combines exact word-boundary skill overlap with Qdrant semantic search and Gemini `with_structured_output(...)` for cited evidence and non-fabricated bullet rewrites.
- **AI Observability (`rag_traces`):** Logs retrieved chunk IDs, cosine similarity scores, model name, and step latencies (`qdrant_ms`, `llm_ms`, `total_ms`) in MongoDB.
- **Resume-Grounded Mock Interviewer:** Generates role- and gap-specific technical questions grounded in Qdrant chunks, scores answers (`1–10`), and tracks session averages in MySQL.
- **Alembic Schema Migrations:** Full version-controlled MySQL schema (`alembic upgrade head`) instead of `create_all()`.

---

## Quickstart (Docker Compose — \$0 Free)

### 1. Configure Environment
```bash
cp .env.example .env
# Add your free Google AI Studio GEMINI_API_KEY inside .env
```

### 2. Start All 4 Services
```bash
docker compose up --build -d
```

### 3. Apply MySQL Migrations
```bash
docker compose exec api alembic upgrade head
```

### 4. Explore & Verify
- **Swagger API Docs:** `http://localhost:8000/docs`
- **Multi-DB Health Check:** `http://localhost:8000/health`
- **Qdrant Dashboard:** `http://localhost:6333/dashboard`

---

## Running Automated Tests
```bash
docker compose exec api pytest -v
```

---

## API Endpoints (`/api/v1`)
- **Auth & User:** `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /user/me`
- **Resumes:** `POST /resumes/upload` (`202`), `GET /resumes/`, `GET /resumes/{id}`, `POST /resumes/{id}/reprocess`, `DELETE /resumes/{id}`
- **Jobs:** `POST /jobs/`, `GET /jobs/`, `GET /jobs/{id}`, `DELETE /jobs/{id}`
- **Matching & Traces:** `POST /matches/`, `GET /matches/{application_id}`, `GET /matches/{application_id}/trace`
- **Applications & Analytics:** `POST /applications/`, `GET /applications/`, `PATCH /applications/{id}`, `DELETE /applications/{id}`, `GET /analytics/summary`
- **Mock Interviews:** `POST /interviews/start`, `POST /interviews/{session_id}/answer`, `GET /interviews/{session_id}`

---

## Documentation
Detailed per-file architecture and design notes live in [`docs/`](docs/).
