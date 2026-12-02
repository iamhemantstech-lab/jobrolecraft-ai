# JobRoleCraft AI — Database Design & Architecture Guide

> A visual and conceptual reference for mastering relational (**MySQL**), document (**MongoDB**), and vector (**Qdrant**) database modeling in **JobRoleCraft AI**.

---

## 1. MySQL Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ refresh_tokens : "has sessions"
    users ||--o{ resumes_meta : "uploads"
    users ||--o{ job_postings : "saves"
    users ||--o{ applications : "tracks"
    users ||--o{ interview_sessions : "practices"

    resumes_meta ||--o{ applications : "used in"
    job_postings ||--o{ applications : "targeted by"
    applications ||--o{ interview_sessions : "spawns"

    users {
        int id PK
        varchar name
        varchar email UK "indexed"
        varchar password "Argon2 hash"
        boolean is_active
        datetime created_at
    }

    refresh_tokens {
        int id PK
        int user_id FK "CASCADE"
        varchar token UK "indexed"
        datetime expires_at
        boolean is_revoked
        datetime created_at
    }

    resumes_meta {
        int id PK
        int user_id FK "CASCADE"
        varchar file_name
        varchar file_path
        varchar mongo_doc_id "links parsed_resumes"
        varchar status "processing | ready | failed"
        text error_message
        datetime created_at
        datetime updated_at
    }

    job_postings {
        int id PK
        int user_id FK "CASCADE"
        varchar title
        varchar company
        varchar experience_level
        varchar mongo_doc_id "links parsed_jds"
        datetime created_at
    }

    applications {
        int id PK
        int user_id FK "CASCADE"
        int job_id FK "CASCADE"
        int resume_id FK "CASCADE"
        varchar status "saved | applied | interview | offer | rejected"
        float match_score
        varchar match_report_mongo_id "links match_reports"
        datetime created_at
        datetime updated_at
    }

    interview_sessions {
        int id PK
        int user_id FK "CASCADE"
        int application_id FK "CASCADE"
        varchar mongo_transcript_id "links interview_transcripts"
        float avg_answer_score
        varchar status "active | completed"
        datetime created_at
    }
```

---

## 2. Polyglot Cross-Database Map (MySQL ↔ MongoDB ↔ Qdrant)

```mermaid
flowchart LR
    subgraph MySQL["MySQL 8 (Relational Source of Truth)"]
        U["users"]
        RM["resumes_meta\n(status, mongo_doc_id)"]
        JP["job_postings\n(title, company, mongo_doc_id)"]
        AP["applications\n(status, match_score,\nmatch_report_mongo_id)"]
        IS["interview_sessions\n(avg_answer_score,\nmongo_transcript_id)"]
    end

    subgraph Mongo["MongoDB 7 (Flexible JSON & Logs)"]
        PR[("parsed_resumes\n{skills[], experience[], projects[]}")]
        PJ[("parsed_jds\n{must_have[], nice_to_have[]}")]
        MR[("match_reports\n{evidence[], missing[], rewrites[]}")]
        IT[("interview_transcripts\n{messages[{q, ans, feedback, score}]}")]
        RT[("rag_traces\n{chunks[], scores[], latency_ms}")]
    end

    subgraph Qdrant["Qdrant (384-Dim Cosine Vectors)"]
        RC[["resume_chunks\npayload: {user_id, resume_id, section}"]]
        JC[["job_chunks\npayload: {user_id, job_id, requirement_type}"]]
    end

    RM -- "mongo_doc_id" --> PR
    RM -. "resume_id + user_id" .-> RC
    JP -- "mongo_doc_id" --> PJ
    JP -. "job_id + user_id" .-> JC
    AP -- "match_report_mongo_id" --> MR
    IS -- "mongo_transcript_id" --> IT
    MR -. "observability" .-> RT
    IT -. "observability" .-> RT
```

---

## 3. Core Database Design Concepts Illustrated Here

### 1. Cardinality (`1:N` and `M:N` via Bridge Table)
- **One-to-Many (`1:N`):** One `User` owns many `ResumeMeta`, `JobPosting`, `RefreshToken`, `Application`, and `InterviewSession` rows.
- **Many-to-Many (`M:N`) Resolved:** A candidate can test **one resume** across **many jobs**, and **one job** against **multiple resume versions**. Instead of forcing `job_id` into `resumes_meta`, **`applications`** acts as a **bridge (junction) table** combining `(user_id, job_id, resume_id)` plus pair-specific attributes (`status`, `match_score`).

### 2. Referential Integrity (`ON DELETE CASCADE`)
- Every foreign key uses `ondelete="CASCADE"`. Deleting a `User`, `JobPosting`, or `ResumeMeta` automatically removes dependent rows in `applications` and `interview_sessions` so MySQL never holds dangling foreign keys.

### 3. Strategic Indexing
- **Indexed:** Primary keys (`id`), unique lookup fields (`users.email`, `refresh_tokens.token`), and every `ForeignKey` (`user_id`, `job_id`, `resume_id`, `application_id`) because `WHERE` and `JOIN` filter on them constantly.
- **Not Indexed:** Long text/payload fields (`error_message`, `file_path`, `mongo_doc_id`) so inserts/updates stay fast and index storage stays lean.

### 4. Why `user_id` Exists on Every Table
- Keeping `user_id` directly on `applications` and `interview_sessions` lets ownership authorization (`WHERE id = ? AND user_id = ?`) run as a single-table indexed lookup without extra `JOIN`s.

### 5. Polyglot State & Observability Pattern
- **MySQL** owns lightweight relational state (`status`, `match_score`, `avg_answer_score`) for ACID guarantees and fast SQL funnel analytics (`JOIN`, `GROUP BY`).
- **MongoDB** owns variable-schema JSON (every resume has different sections) and append-heavy logs (`interview_transcripts`, `rag_traces`).
- **Qdrant** owns `384`-dim embeddings with mandatory `user_id` payload filters for strict tenant isolation.

> **Tip:** For an interactive clickable diagram, open `database_design_visual.html` in any browser!
