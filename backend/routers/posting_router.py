"""Posting router endpoints."""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.schemas import PostRequest, PostResponse, JournalLine
from backend.services.posting_service import propose_entry

router = APIRouter(prefix="/api/post", tags=["Posting"])


@router.post("", response_model=PostResponse)
async def post(request: PostRequest):
    """Propose journal entry for transaction."""
    try:
        entry = propose_entry(
            amount=request.amount,
            vendor=request.vendor,
            date=request.date,
            category=request.category,
            notes=request.notes
        )
        
        return PostResponse(
            narration=entry.narration,
            lines=[
                JournalLine(account=line.account, debit=line.debit, credit=line.credit)
                for line in entry.lines
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error proposing journal entry: {str(e)}")

