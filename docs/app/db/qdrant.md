# `app/db/qdrant.py` — Documentation

## 1. Why This File Is Used
`app/db/qdrant.py` sets up the **Qdrant vector database client** and ensures the project's vector collections exist on startup. Qdrant powers **semantic similarity search** for RAG (matching job requirements against resume sections by meaning rather than exact words alone) while enforcing strict per-user data isolation.

---

## 2. Key Components
- **`COLLECTIONS = ("resume_chunks", "job_chunks")`:**
  - `resume_chunks`: Stores embedded chunks from each user's uploaded resumes.
  - `job_chunks`: Stores embedded requirement/responsibility chunks from job descriptions.
- **`VECTOR_SIZE = 384`:**
  - Matches the exact output embedding dimension of `BAAI/bge-small-en-v1.5`.
- **`qdrant_client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)`:**
  - Connects to the Qdrant container (`qdrant:6333`).
- **`init_qdrant_collections()`:**
  - Checks `qdrant_client.collection_exists(collection_name=name)` for both collections and creates any missing collection using `Distance.COSINE` similarity.

---

## 3. Use Cases in Detail
- **Startup Bootstrapping:** Called inside `app/main.py`'s `lifespan` so collections exist immediately on a clean Docker start.
- **Resume & JD Ingestion (`app/rag/`):** Upserts chunk vectors alongside metadata payloads (`{"user_id": ..., "resume_id": ..., "section": ..., "text": ...}`).
- **Multi-User Isolation (Security):** Every retrieval query passes a mandatory Qdrant payload filter (`user_id == current_user.id`), preventing User A's resume vectors from ever leaking into User B's search results.
- **Cleanup on Delete:** Deleting a resume or job removes its matching points from Qdrant by payload filter (`resume_id` / `job_id`).

---

## 4. Impact (What Happens If Changed or Misconfigured)
- **`VECTOR_SIZE` mismatch:** If you switch embedding models (e.g., to a 768-dim or 1536-dim model) without recreating the Qdrant collections with the matching dimension, Qdrant rejects every vector upsert/query.
- **Changing `Distance.COSINE`:** Cosine distance normalizes vector direction for text semantics; switching metrics without re-indexing changes score thresholds and breaks similarity comparisons.
- **Forgetting `user_id` filter during retrieval:** Causes cross-user data leakage across shared `resume_chunks` / `job_chunks` collections.
- **Running `init_qdrant_collections()` without `collection_exists` check:** Recreating or creating an already-existing collection raises an error (or wipes existing vectors if `recreate_collection` is used carelessly).
