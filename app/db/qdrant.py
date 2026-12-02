from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
from app.config import settings

COLLECTIONS = ("resume_chunks", "job_chunks")
VECTOR_SIZE = 384  # Matches BAAI/bge-small-e

qdrant_client = QdrantClient(
    host=settings.QDRANT_HOST, 
    port=settings.QDRANT_PORT
)

def init_qdrant_collections() -> None:
    """Create Qdrant vector collections on startup if they do not exist."""
    for name in COLLECTIONS:
        if not qdrant_client.collection_exists(collection_name=name): # Prevents crashing on app restarts when the collections already exist inside Qdrant's persistent Docker volume.
            qdrant_client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(
                    size=VECTOR_SIZE,
                    distance=Distance.COSINE, # Standard similarity metric for text embeddings (measures angle/meaning similarity rather than raw vector length)
                ),
            )