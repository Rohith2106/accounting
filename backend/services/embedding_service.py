"""Embedding service for vector similarity."""
import warnings
from typing import Optional, List

warnings.filterwarnings("ignore", message=".*torch.classes.*")
warnings.filterwarnings("ignore", category=RuntimeWarning, module="torch")

try:
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    SentenceTransformer = None

from backend.config import EMBEDDINGS_MODEL_NAME

# Initialize embeddings model
if EMBEDDINGS_AVAILABLE:
    embeddings_model = SentenceTransformer(EMBEDDINGS_MODEL_NAME)
else:
    embeddings_model = None


def create_embedding(text: str) -> Optional[List[float]]:
    """Create embedding for text."""
    if not EMBEDDINGS_AVAILABLE or not embeddings_model:
        return None
    try:
        embedding = embeddings_model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
    except Exception:
        return None


def create_transaction_text(vendor: Optional[str], date: Optional[str], amount: Optional[float], raw_text: Optional[str] = None) -> str:
    """Create a text representation of a transaction for embedding."""
    parts = []
    if vendor:
        parts.append(f"vendor={vendor}")
    if date:
        parts.append(f"date={date}")
    if amount is not None:
        parts.append(f"amount={amount:.2f}")
    if raw_text:
        parts.append(f"text={raw_text[:200]}")  # Use first 200 chars of raw text
    return " ".join(parts)

