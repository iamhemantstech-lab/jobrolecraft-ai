# `app/db/mongo.py` — Documentation

## 1. Why This File Is Used
`app/db/mongo.py` manages the **MongoDB connection client and database accessor**. In `JobRoleCraft AI`, MongoDB handles semi-structured, variable-schema JSON documents and append-heavy logs that do not fit neatly into fixed MySQL columns.

---

## 2. Key Components
- **`client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=3000)`:**
  - Creates a thread-safe PyMongo client with connection pooling built in.
  - `serverSelectionTimeoutMS=3000` caps connection-discovery timeouts at 3 seconds (instead of PyMongo's 30-second default), keeping `/health` checks and error responses fast if MongoDB is down.
- **`mongo_db = client[settings.MONGO_DB_NAME]`:**
  - Selects the application's MongoDB database (`jobrolecraft_mongo`).
- **`get_mongo_db()`:**
  - Clean accessor function usable with FastAPI `Depends(get_mongo_db)` or direct service imports.

---

## 3. Use Cases in Detail
MongoDB stores **5 core collections** in this project:
1. **`parsed_resumes`:** Extracted resume structures (`skills`, variable `experience[]`, `projects[]`, `education[]`) whose fields differ wildly across candidates.
2. **`parsed_jds`:** Structured `must_have_skills`, `nice_to_have_skills`, and `responsibilities` extracted from job descriptions.
3. **`match_reports`:** Detailed RAG gap-analysis JSON (matched evidence, similarity scores, bullet rewrite suggestions).
4. **`interview_transcripts`:** Nested multi-turn Q&A arrays, AI feedback, and per-answer scores.
5. **`rag_traces`:** AI observability logs storing retrieved chunk IDs, cosine scores, step latencies, and model name per RAG call.

*(MySQL stores the lightweight `mongo_doc_id` string reference so relational metadata and rich JSON stay cleanly linked.)*

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **Removing `serverSelectionTimeoutMS=3000`:** If the `mongo` container stops, `/health` and API endpoints freeze for 30 seconds before raising `ServerSelectionTimeoutError`.
- **Closing `client` mid-request:** Unlike SQLAlchemy sessions, PyMongo `MongoClient` manages its own internal pool and should stay alive for the app's entire lifetime (closed only once in `app/main.py`'s `lifespan` shutdown).
- **Duplicating relational fields in MongoDB without sync:** Storing `status` or ownership separately without treating MySQL as the source of truth leads to inconsistent states across databases.
