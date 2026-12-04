# JobRoleCraft AI — Frontend Integration Plan (React + Vite)

> **Goal:** Add a clean, modern, **100% free** frontend UI for `JobRoleCraft AI` without duplicating backend logic or adding unnecessary SSR complexity.

---

## 1. Recommended Tech Stack & Why

| Tool | Role | Why Chosen Over Alternatives |
| :--- | :--- | :--- |
| **React + Vite** | Core SPA framework | Faster and simpler than **Next.js** because all app screens sit behind login (no SEO/SSR needed) and FastAPI already owns all API, auth, and DB logic. Stronger for portfolios than **Streamlit**. |
| **TypeScript** | Static typing | Mirrors Pydantic schemas (`UserResponse`, `MatchReportResponse`, `InterviewSessionResponse`) cleanly and catches API payload mismatches early. |
| **Tailwind CSS + shadcn/ui** | Styling & UI components | Ready-to-use accessible components (cards, file dropzones, badges, dialogs) with zero subscription cost. |
| **TanStack Query (React Query)** | Server state & polling | Built-in `refetchInterval` polls `GET /api/v1/resumes/{id}` cleanly until `status === "ready"`, plus automatic caching and loading/error states. |
| **Axios (or Fetch wrapper)** | HTTP client | Cleanly attaches `Authorization: Bearer <access_token>`, enables `withCredentials: true` for `HttpOnly` cookies, and handles silent `401 → /auth/refresh` retries. |
| **Recharts** | Data visualization | Renders funnel stage charts and per-company match scores directly from `GET /api/v1/analytics/summary`. |

---

## 2. One Backend Update Required First

Before a browser app on `http://localhost:5173` (Vite dev) or `http://localhost:3000` can talk to FastAPI on `http://localhost:8000`, enable **`CORSMiddleware`** in `app/main.py`:

- `allow_origins`: `["http://localhost:5173", "http://localhost:3000"]` (configurable via `.env` `CORS_ORIGINS`)
- `allow_credentials`: **`True`** *(mandatory so browsers send and receive the `HttpOnly` `refresh_token` cookie on `/api/v1/auth/refresh` and `/logout`)*
- `allow_methods`: `["*"]`
- `allow_headers`: `["*"]`

---

## 3. Browser Authentication Architecture

```mermaid
sequenceDiagram
    actor User
    participant React as React SPA (Memory: access_token)
    participant API as FastAPI Backend

    User->>React: Submit Login Form
    React->>API: POST /api/v1/auth/login (withCredentials: true)
    API-->>React: JSON { access_token } + Set-Cookie: refresh_token (HttpOnly)
    React->>React: Keep access_token in memory/state

    React->>API: GET /api/v1/resumes/ (Authorization: Bearer access_token)
    alt Access Token Expired (401)
        React->>API: POST /api/v1/auth/refresh (Browser sends HttpOnly cookie)
        API-->>React: New access_token + rotated HttpOnly cookie
        React->>API: Retry original request automatically
    end
```

---

## 4. Screen-by-Screen UI Plan (Mapped to Backend Routes)

### Page 1: Auth (`/login`, `/register`)
- **Endpoints:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`
- **Features:** Form validation, error alerts (`409`, `401`), redirect to Dashboard on login.

### Page 2: Dashboard & Analytics (`/`)
- **Endpoints:** `GET /api/v1/analytics/summary`, `GET /api/v1/applications/`
- **Features:**
  - KPI cards (`Total Applications`, `Avg Match Score`, `Interview Conversion %`, `Avg Mock Interview Score`)
  - Funnel stage bar chart (`saved → applied → interview → offer → rejected`) via Recharts
  - Company breakdown table (`by_company`)

### Page 3: Resumes (`/resumes`)
- **Endpoints:** `POST /api/v1/resumes/upload`, `GET /api/v1/resumes/`, `GET /api/v1/resumes/{id}`, `POST /api/v1/resumes/{id}/reprocess`, `DELETE /api/v1/resumes/{id}`
- **Features:**
  - Drag-and-drop `.pdf` / `.txt` uploader (`<= 5 MB`)
  - Live status pill (`processing` spinner → `ready` green / `failed` red + Retry button) using TanStack Query polling
  - Expandable parsed resume viewer (`skills`, `experience`, `projects`, `education`)

### Page 4: Jobs & Hybrid Match Report (`/jobs`, `/matches/:applicationId`)
- **Endpoints:** `POST /api/v1/jobs/`, `GET /api/v1/jobs/`, `POST /api/v1/matches/`, `GET /api/v1/matches/{id}`, `GET /api/v1/matches/{id}/trace`
- **Features:**
  - Paste Job Description form + saved jobs list
  - "Run Match" selector (`resume_id` + `job_id`)
  - Score breakdown gauge (`Overall`, `Keyword Score`, `Semantic Score`)
  - Green chips (`matched_skills`) vs. Red chips (`missing_skills`)
  - Side-by-side **Bullet Rewrites** (`original` → `improved` + `reason`) and **Matched Evidence Citations**
  - Collapsible **"RAG Debug Trace"** drawer showing retrieved Qdrant chunks, cosine scores, and `qdrant_ms` / `llm_ms` latencies

### Page 5: Application Tracker & Mock Interview Coach (`/applications`, `/interviews/:sessionId`)
- **Endpoints:** `PATCH /api/v1/applications/{id}`, `POST /api/v1/interviews/start`, `POST /api/v1/interviews/{id}/answer`, `GET /api/v1/interviews/{id}`
- **Features:**
  - Stage switcher dropdown (`saved`, `applied`, `interview`, `offer`, `rejected`)
  - Interactive multi-turn interview chat UI showing current question, score badge (`1–10`), `strengths[]`, `improvements[]`, and final session summary (`avg_answer_score`)

---

## 5. Build & Docker Integration Phases

- [ ] **Phase F1 — CORS + Project Bootstrap:** Add `CORSMiddleware` to `app/main.py`; scaffold `frontend/` with Vite (`react-ts`), Tailwind CSS, shadcn/ui, React Router, and TanStack Query.
- [ ] **Phase F2 — Auth & Layout Shell:** Build Axios refresh interceptor, Login/Register pages, and protected sidebar layout (`GET /user/me`).
- [ ] **Phase F3 — Resumes & Jobs Flows:** Build file upload + async status polling + JD manager.
- [ ] **Phase F4 — Match Report & Trace Viewer:** Build hybrid match runner, citations, bullet rewrites, and RAG trace drawer.
- [ ] **Phase F5 — Pipeline, Analytics & Mock Interview UI:** Build funnel tracker, Recharts analytics, and interactive interview chat.
- [ ] **Phase F6 — Dockerize Frontend:** Add a multi-stage `frontend/Dockerfile` (`node` build → `nginx:alpine` static serve) as a `frontend` service in `docker-compose.yml` so `docker compose up --build` runs the entire full-stack app in one command.
