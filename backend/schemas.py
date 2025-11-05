"""Pydantic schemas for request/response models."""
from pydantic import BaseModel
from typing import Optional, Dict, Any, List


class OCRResult(BaseModel):
    raw_text: str
    vendor: Optional[str] = None
    date: Optional[str] = None
    amount: Optional[float] = None


class SaveToLedgerRequest(BaseModel):
    vendor: Optional[str] = None
    date: Optional[str] = None
    amount: Optional[float] = None
    raw_text: Optional[str] = None
    category: Optional[str] = None
    notes: Optional[str] = None
    narration: Optional[str] = None
    lines: Optional[List[Dict[str, Any]]] = None


class SaveToLedgerResponse(BaseModel):
    success: bool
    entry_id: Optional[int] = None
    is_duplicate: bool = False
    duplicate: bool = False  # Alias for frontend compatibility
    duplicate_score: Optional[float] = None
    duplicate_info: Optional[Dict[str, Any]] = None
    existing_entry: Optional[Dict[str, Any]] = None
    message: str


class ClassifyRequest(BaseModel):
    amount: Optional[float] = None
    vendor: Optional[str] = None
    date: Optional[str] = None
    notes: Optional[str] = None


class ClassifyResponse(BaseModel):
    category: str


class PostRequest(BaseModel):
    amount: Optional[float] = None
    vendor: Optional[str] = None
    date: Optional[str] = None
    category: str
    notes: Optional[str] = None


class JournalLine(BaseModel):
    account: str
    debit: float
    credit: float


class PostResponse(BaseModel):
    narration: str
    lines: List[JournalLine]


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str


class DuplicateScanRequest(BaseModel):
    sim_threshold: float = 0.85
    amount_tolerance: float = 0.01
    max_days_apart: int = 7


class DuplicatePair(BaseModel):
    left_id: int
    right_id: int
    score: float
    reason: str
    left_entry: Dict[str, Any]
    right_entry: Dict[str, Any]


class DuplicateScanResponse(BaseModel):
    duplicates: List[DuplicatePair]


