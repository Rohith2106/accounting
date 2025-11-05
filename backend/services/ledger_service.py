"""Ledger service for database operations."""
from typing import Optional, List, Dict, Any
from datetime import datetime
import dateparser
from sqlalchemy import select

from backend.database import get_db_session
from backend.models import LedgerEntry
from backend.services.embedding_service import create_embedding, create_transaction_text


def save_entry_to_db(
    vendor: Optional[str],
    date_str: Optional[str],
    amount: Optional[float],
    raw_text: Optional[str] = None,
    category: Optional[str] = None,
    notes: Optional[str] = None,
    narration: Optional[str] = None,
    lines: Optional[List[Dict[str, Any]]] = None,
) -> int:
    """Save entry to database and return entry ID."""
    # Parse date
    date_obj = None
    if date_str:
        try:
            if isinstance(date_str, str):
                date_obj = datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
            else:
                date_obj = dateparser.parse(date_str).date()
        except Exception:
            try:
                date_obj = dateparser.parse(date_str).date()
            except Exception:
                pass
    
    # Create embedding
    transaction_text = create_transaction_text(
        vendor,
        date_str,
        amount,
        raw_text or notes or narration
    )
    embedding = create_embedding(transaction_text)
    
    # Save to database
    with get_db_session() as session:
        entry = LedgerEntry(
            date=date_obj,
            vendor=vendor,
            category=category,
            amount=amount,
            raw_text=raw_text[:5000] if raw_text else None,
            notes=notes[:5000] if notes else None,
            narration=narration[:1024] if narration else None,
            lines=lines,
            embedding=embedding
        )
        session.add(entry)
        session.flush()
        entry_id = entry.id
    
    return entry_id


def get_all_entries():
    """Get all ledger entries ordered by ID descending."""
    with get_db_session() as session:
        # Use SQLAlchemy 2.0 style query
        stmt = select(LedgerEntry).order_by(LedgerEntry.id.desc())
        entries = session.execute(stmt).scalars().all()
        
        return [
            {
                "id": e.id,
                "date": e.date.isoformat() if e.date else None,
                "vendor": e.vendor,
                "category": e.category,
                "amount": e.amount,
                "raw_text": e.raw_text,
                "notes": e.notes,
                "narration": e.narration,
                "lines": e.lines,
            }
            for e in entries
        ]


def delete_entry(entry_id: int) -> bool:
    """Delete a ledger entry by ID. Returns True if deleted, False if not found."""
    with get_db_session() as session:
        # Use SQLAlchemy 2.0 style query
        stmt = select(LedgerEntry).filter(LedgerEntry.id == entry_id)
        entry = session.execute(stmt).scalar_one_or_none()
        if not entry:
            return False
        session.delete(entry)
        return True

