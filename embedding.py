from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)

embedder = None

def get_embedder():
    global embedder
    if embedder is None:
        logger.info("Initializing SentenceTransformer Embedding Engine...")
        embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", cache_folder="./model_cache")
    return embedder

def get_embeddings(texts):
    """Encodes a massive batch of strings into vector space."""
    return get_embedder().encode(texts)

def get_single_embedding(text):
    """Encodes a single query string for nearest neighbor searching."""
    return get_embedder().encode([text]).astype("float32")
