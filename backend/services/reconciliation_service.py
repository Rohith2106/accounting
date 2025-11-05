"""Reconciliation service for matching ledger with bank transactions."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from rapidfuzz import fuzz
from datetime import datetime, timedelta

from backend.database import get_db_session
from backend.models import LedgerEntry
from backend.services.embedding_service import create_embedding, create_transaction_text


def reconcile_transactions(bank_csv_data: List[Dict[str, Any]], sim_threshold: float = 0.85) -> Dict[str, Any]:
    """Reconcile ledger entries with bank transactions."""
    # Get all ledger entries
    with get_db_session() as session:
        from sqlalchemy import select
        stmt = select(LedgerEntry)
        ledger_entries = session.execute(stmt).scalars().all()
    
    ledger_txns = []
    for entry in ledger_entries:
        ledger_txns.append({
            "id": entry.id,
            "date": entry.date.isoformat() if entry.date else None,
            "vendor": entry.vendor,
            "amount": entry.amount,
            "memo": entry.narration or entry.notes or entry.raw_text or "",
        })
    
    if not ledger_txns or not bank_csv_data:
        return {
            "matched": [],
            "unmatched_ledger": ledger_txns,
            "unmatched_bank": bank_csv_data,
        }
    
    # Create embeddings for matching
    ledger_texts = [
        create_transaction_text(
            t["vendor"],
            t["date"],
            t["amount"],
            t["memo"]
        )
        for t in ledger_txns
    ]
    
    bank_texts = [
        create_transaction_text(
            t.get("vendor") or t.get("memo", ""),
            t.get("date"),
            t.get("amount"),
            t.get("memo", "")
        )
        for t in bank_csv_data
    ]
    
    # Get embeddings
    ledger_embeddings = []
    bank_embeddings = []
    
    for text in ledger_texts:
        emb = create_embedding(text)
        if emb:
            ledger_embeddings.append(emb)
        else:
            ledger_embeddings.append(None)
    
    for text in bank_texts:
        emb = create_embedding(text)
        if emb:
            bank_embeddings.append(emb)
        else:
            bank_embeddings.append(None)
    
    # Match transactions
    matched = []
    matched_ledger_idx = set()
    matched_bank_idx = set()
    
    for i, ledger_txn in enumerate(ledger_txns):
        if ledger_embeddings[i] is None:
            continue
            
        best_match_idx = None
        best_score = 0.0
        
        for j, bank_txn in enumerate(bank_csv_data):
            if j in matched_bank_idx or bank_embeddings[j] is None:
                continue
            
            # Amount match
            if abs((ledger_txn.get("amount") or 0) - (bank_txn.get("amount") or 0)) > 0.01:
                continue
            
            # Embedding similarity
            emb_sim = float(cosine_similarity([ledger_embeddings[i]], [bank_embeddings[j]])[0][0])
            
            # Vendor similarity
            vendor_sim = 0.0
            if ledger_txn.get("vendor") and bank_txn.get("vendor"):
                vendor_sim = fuzz.token_set_ratio(
                    str(ledger_txn["vendor"]).lower(),
                    str(bank_txn["vendor"]).lower()
                ) / 100.0
            
            # Combined score
            combined_score = max(emb_sim, vendor_sim)
            
            if combined_score > best_score and combined_score >= sim_threshold:
                best_score = combined_score
                best_match_idx = j
        
        if best_match_idx is not None:
            matched.append({
                "ledger": ledger_txn,
                "bank": bank_csv_data[best_match_idx],
                "score": best_score,
            })
            matched_ledger_idx.add(i)
            matched_bank_idx.add(best_match_idx)
    
    unmatched_ledger = [ledger_txns[i] for i in range(len(ledger_txns)) if i not in matched_ledger_idx]
    unmatched_bank = [bank_csv_data[i] for i in range(len(bank_csv_data)) if i not in matched_bank_idx]
    
    return {
        "matched": matched,
        "unmatched_ledger": unmatched_ledger,
        "unmatched_bank": unmatched_bank,
    }

