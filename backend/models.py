"""Database models."""
from sqlalchemy import Column, Integer, String, Float, Date, JSON
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class LedgerEntry(Base):
    """Ledger entry model for storing receipt/transaction data."""
    __tablename__ = "ledger_entries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=True)
    vendor = Column(String(255), nullable=True)
    category = Column(String(255), nullable=True)  # Classification category
    amount = Column(Float, nullable=True)
    raw_text = Column(String(5000), nullable=True)
    notes = Column(String(5000), nullable=True)  # Transaction notes
    narration = Column(String(1024), nullable=True)  # Journal entry narration
    lines = Column(JSON, nullable=True)  # Journal entry lines (debit/credit)
    embedding = Column(JSON, nullable=True)  # Store embedding as JSON array

