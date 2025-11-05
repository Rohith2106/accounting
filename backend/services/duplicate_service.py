"""Duplicate detection service using vector similarity."""
from typing import Optional, Dict, Any
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from rapidfuzz import fuzz
from sqlalchemy import select

from backend.database import get_db_session
from backend.models import LedgerEntry
from backend.services.embedding_service import create_embedding, create_transaction_text
from backend.config import SIMILARITY_THRESHOLD


def check_duplicate(vendor: Optional[str], date: Optional[str], amount: Optional[float], raw_text: Optional[str] = None, similarity_threshold: float = SIMILARITY_THRESHOLD) -> Optional[Dict[str, Any]]:
    """Check if transaction already exists in ledger using vector similarity."""
    from backend.services.embedding_service import EMBEDDINGS_AVAILABLE
    
    if not EMBEDDINGS_AVAILABLE:
        return None
    
    new_text = create_transaction_text(vendor, date, amount, raw_text)
    new_embedding = create_embedding(new_text)
    
    if not new_embedding:
        return None
    
    with get_db_session() as session:
        # Use SQLAlchemy 2.0 style query
        stmt = select(LedgerEntry)
        existing_entries = session.execute(stmt).scalars().all()
        
        if not existing_entries:
            return None
        
        # Get embeddings for existing entries
        existing_embeddings = []
        entry_ids = []
        
        for entry in existing_entries:
            # Use stored embedding or create new one
            if entry.embedding:
                existing_embeddings.append(entry.embedding)
            else:
                entry_text = create_transaction_text(
                    entry.vendor,
                    entry.date.isoformat() if entry.date else None,
                    entry.amount,
                    entry.raw_text
                )
                emb = create_embedding(entry_text)
                if emb:
                    existing_embeddings.append(emb)
                    # Update entry with embedding
                    entry.embedding = emb
                else:
                    continue
            
            entry_ids.append(entry.id)
        
        if not existing_embeddings:
            return None
        
        # Calculate cosine similarity
        Q = np.array([new_embedding])
        E = np.array(existing_embeddings)
        similarities = cosine_similarity(Q, E)[0]
        
        # Find best match
        best_idx = np.argmax(similarities)
        best_similarity = float(similarities[best_idx])
        
        # Check amount similarity (fuzzy match)
        amount_match = True
        if amount is not None and existing_entries[best_idx].amount is not None:
            amount_diff = abs(amount - existing_entries[best_idx].amount)
            if amount_diff > 0.01:  # More than 1 cent difference
                amount_match = False
        
        # Check vendor similarity (fuzzy string match)
        vendor_similarity = 0.0
        if vendor and existing_entries[best_idx].vendor:
            vendor_similarity = fuzz.token_set_ratio(
                vendor.lower(),
                existing_entries[best_idx].vendor.lower()
            ) / 100.0
        
        # Combined score: embedding similarity + vendor similarity
        combined_score = max(best_similarity, vendor_similarity)
        
        if combined_score >= similarity_threshold and amount_match:
            duplicate_entry = existing_entries[best_idx]
            return {
                "is_duplicate": True,
                "similarity_score": combined_score,
                "embedding_similarity": best_similarity,
                "vendor_similarity": vendor_similarity,
                "existing_entry": {
                    "id": duplicate_entry.id,
                    "date": duplicate_entry.date.isoformat() if duplicate_entry.date else None,
                    "vendor": duplicate_entry.vendor,
                    "amount": duplicate_entry.amount,
                    "raw_text": duplicate_entry.raw_text[:200] if duplicate_entry.raw_text else None,
                }
            }
    
    return None
