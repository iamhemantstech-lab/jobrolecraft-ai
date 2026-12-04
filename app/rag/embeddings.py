from functools import lru_cache

from fastembed import TextEmbedding

from app.config import settings


@lru_cache(maxsize=1) # list recently used decorator
def get_embedding_model() -> TextEmbedding:
    """Load the local FastEmbed model once and cache it across requests."""
    return TextEmbedding(model_name=settings.EMBEDDING_MODEL)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate 384-dim embeddings for a batch of resume or job chunks."""
    if not texts:
        return []
    model = get_embedding_model()
    return [vector.tolist() for vector in model.embed(texts)]


def embed_query(text: str) -> list[float]:
    """Generate a 384-dim retrieval query embedding tuned for search."""
    model = get_embedding_model()
    return next(model.query_embed(text)).tolist()
