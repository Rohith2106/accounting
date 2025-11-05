"""Duplicate scan router endpoints."""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timedelta
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from rapidfuzz import fuzz

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.schemas import DuplicateScanRequest, DuplicateScanResponse, DuplicatePair
from backend.database import get_db_session
from backend.models import LedgerEntry
from backend.services.embedding_service import create_embedding, create_transaction_text, EMBEDDINGS_AVAILABLE
from sqlalchemy import select

router = APIRouter(prefix="/api/duplicates", tags=["Duplicates"])


@router.post("/scan", response_model=DuplicateScanResponse)
async def scan_duplicates(request: DuplicateScanRequest):
    """Scan for duplicate entries."""
    if not EMBEDDINGS_AVAILABLE:
        return DuplicateScanResponse(duplicates=[])
    
    try:
        with get_db_session() as session:
            stmt = select(LedgerEntry)
            entries = session.execute(stmt).scalars().all()
        
        if len(entries) < 2:
            return DuplicateScanResponse(duplicates=[])
        
        duplicates = []
        
        # Create embeddings for all entries
        entry_embeddings = []
        entry_texts = []
        
        for entry in entries:
            text = create_transaction_text(
                entry.vendor,
                entry.date.isoformat() if entry.date else None,
                entry.amount,
                entry.raw_text or entry.notes or entry.narration
            )
            entry_texts.append(text)
            emb = create_embedding(text)
            entry_embeddings.append(emb if emb else None)
        
        # Compare all pairs
        for i in range(len(entries)):
            if entry_embeddings[i] is None:
                continue
                
            for j in range(i + 1, len(entries)):
                if entry_embeddings[j] is None:
                    continue
                
                entry1 = entries[i]
                entry2 = entries[j]
                
                # Check date difference
                if entry1.date and entry2.date:
                    days_diff = abs((entry1.date - entry2.date).days)
                    if days_diff > request.max_days_apart:
                        continue
                
                # Amount tolerance check
                if entry1.amount is not None and entry2.amount is not None:
                    amount_diff = abs(entry1.amount - entry2.amount)
                    if amount_diff > request.amount_tolerance:
                        continue
                
                # Embedding similarity
                emb_sim = float(cosine_similarity([entry_embeddings[i]], [entry_embeddings[j]])[0][0])
                
                # Vendor similarity
                vendor_sim = 0.0
                if entry1.vendor and entry2.vendor:
                    vendor_sim = fuzz.token_set_ratio(
                        entry1.vendor.lower(),
                        entry2.vendor.lower()
                    ) / 100.0
                
                # Combined score
                combined_score = max(emb_sim, vendor_sim)
                
                if combined_score >= request.sim_threshold:
                    reason = "embedding" if emb_sim >= vendor_sim else "vendor"
                    
                    duplicates.append(DuplicatePair(
                        left_id=entry1.id,
                        right_id=entry2.id,
                        score=combined_score,
                        reason=reason,
                        left_entry={
                            "id": entry1.id,
                            "date": entry1.date.isoformat() if entry1.date else None,
                            "vendor": entry1.vendor,
                            "amount": entry1.amount,
                            "narration": entry1.narration,
                        },
                        right_entry={
                            "id": entry2.id,
                            "date": entry2.date.isoformat() if entry2.date else None,
                            "vendor": entry2.vendor,
                            "amount": entry2.amount,
                            "narration": entry2.narration,
                        },
                    ))
        
        return DuplicateScanResponse(duplicates=duplicates)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error scanning duplicates: {str(e)}")

