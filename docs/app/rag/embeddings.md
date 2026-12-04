# `app/rag/embeddings.py` — Documentation

## 1. Why This File Is Used
`app/rag/embeddings.py` converts plain text (resume bullets, JD requirements, and search queries) into **384-dimensional numeric vectors** locally on CPU using `fastembed` (`BAAI/bge-small-en-v1.5`)—with **\$0 API cost** and zero external rate limits.

---

## 2. Key Functions
- **`get_embedding_model()` (`@lru_cache(maxsize=1)`):**
  - Instantiates `TextEmbedding(model_name=settings.EMBEDDING_MODEL)` **once** and keeps it cached in memory for the lifetime of the container.
- **`embed_texts(texts: list[str]) -> list[list[float]]`:**
  - Batch-embeds document chunks (for upserting into Qdrant `resume_chunks` or `job_chunks`), converting NumPy arrays to standard Python `list[float]`.
- **`embed_query(text: str) -> list[float]`:**
  - Embeds a single search query using `model.query_embed(...)` (which applies `BGE`'s retrieval query instruction prefix automatically for higher search accuracy).

---

## 3. Use Cases in Detail
- **Resume & JD Ingestion (Steps 6–7):** Calls `embed_texts(chunks)` once per uploaded resume or job posting before upserting points to Qdrant.
- **Semantic Matching & Mock Interviews (Step 8 & 10):** Calls `embed_query(requirement_text)` to search `resume_chunks` inside Qdrant.

---

## 4. Impact
- **Without `@lru_cache(maxsize=1)`:** Every upload or match request would reload the ONNX model from disk, adding seconds of delay and spiking RAM usage.
- **Mixing up `EMBEDDING_MODEL` dimension with Qdrant `VECTOR_SIZE`:** Changing `EMBEDDING_MODEL` in `.env` to a 768-dim model without recreating Qdrant's 384-dim collections will cause Qdrant upsert/search errors.
- **Using `embed` instead of `query_embed` for search queries:** Slightly reduces retrieval precision on BGE models that expect an asymmetric query prefix.
