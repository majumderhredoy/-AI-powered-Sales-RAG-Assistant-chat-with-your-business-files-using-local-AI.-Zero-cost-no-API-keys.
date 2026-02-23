import logging
import requests
from typing import List

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
BATCH_SIZE = 10  # Process 10 chunks at once


def get_embedding(text: str) -> List[float]:
    """Convert a single text into a vector embedding."""
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/embeddings",
            json={"model": EMBEDDING_MODEL, "prompt": text},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["embedding"]
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        return []


def get_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """
    Convert multiple texts into embeddings.
    Logs every 50 chunks instead of every single one — much cleaner!
    """
    embeddings = []
    total = len(texts)

    for i, text in enumerate(texts):
        if i % 50 == 0:
            logger.info(f"Embedding progress: {i}/{total} chunks...")
        embedding = get_embedding(text)
        if embedding:
            embeddings.append(embedding)
        else:
            embeddings.append([0.0] * 768)

    logger.info(f"✅ Done! Generated {len(embeddings)} embeddings")
    return embeddings


def check_ollama_connection() -> bool:
    """Check if Ollama is running."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return response.status_code == 200
    except Exception:
        return False