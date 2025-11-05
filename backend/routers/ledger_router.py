"""Ledger router endpoints."""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.schemas import SaveToLedgerRequest, SaveToLedgerResponse
from backend.services.ledger_service import save_entry_to_db, get_all_entries, delete_entry
from backend.services.duplicate_service import check_duplicate

router = APIRouter(prefix="/api/ledger", tags=["Ledger"])


@router.post("/save", response_model=SaveToLedgerResponse)
async def save_to_ledger(request: SaveToLedgerRequest):
    """
    Save OCR data to ledger after checking for duplicates using vector database.
    Returns duplicate information if found, otherwise saves the entry.
    """
    # Check for duplicates
    duplicate_check = check_duplicate(
        vendor=request.vendor,
        date=request.date,
        amount=request.amount,
        raw_text=request.raw_text or request.notes,
        similarity_threshold=0.85
    )
    
    if duplicate_check and duplicate_check.get("is_duplicate"):
        return SaveToLedgerResponse(
            success=False,
            is_duplicate=True,
            duplicate=True,  # For frontend compatibility
            duplicate_score=duplicate_check.get("similarity_score"),
            duplicate_info=duplicate_check,
            existing_entry=duplicate_check.get("existing_entry"),
            message=f"Potential duplicate detected! Similarity: {duplicate_check['similarity_score']:.1%}. Use /api/ledger/save-force to save anyway."
        )
    
    # No duplicate found, save to ledger
    try:
        entry_id = save_entry_to_db(
            vendor=request.vendor,
            date_str=request.date,
            amount=request.amount,
            raw_text=request.raw_text,
            category=request.category,
            notes=request.notes,
            narration=request.narration,
            lines=request.lines
        )
        
        return SaveToLedgerResponse(
            success=True,
            entry_id=entry_id,
            is_duplicate=False,
            duplicate=False,
            message="Entry saved successfully to ledger"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving to ledger: {str(e)}")


@router.post("/save-force", response_model=SaveToLedgerResponse)
async def save_to_ledger_force(request: SaveToLedgerRequest):
    """
    Force save OCR data to ledger even if duplicate is detected.
    Use this endpoint when user approves saving despite duplicate detection.
    """
    try:
        entry_id = save_entry_to_db(
            vendor=request.vendor,
            date_str=request.date,
            amount=request.amount,
            raw_text=request.raw_text,
            category=request.category,
            notes=request.notes,
            narration=request.narration,
            lines=request.lines
        )
        
        return SaveToLedgerResponse(
            success=True,
            entry_id=entry_id,
            is_duplicate=False,
            duplicate=False,
            message="Entry saved successfully to ledger (forced save)"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving to ledger: {str(e)}")


@router.get("")
async def get_ledger_entries():
    """Get all ledger entries."""
    try:
        entries = get_all_entries()
        return entries
    except Exception as e:
        import traceback
        error_detail = str(e)
        traceback_str = traceback.format_exc()
        print(f"Error retrieving ledger: {error_detail}")
        print(traceback_str)
        raise HTTPException(status_code=500, detail=f"Error retrieving ledger: {error_detail}")


@router.delete("/{entry_id}")
async def delete_ledger_entry(entry_id: int):
    """Delete a ledger entry by ID."""
    try:
        deleted = delete_entry(entry_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Entry not found")
        return {"success": True, "message": "Entry deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting entry: {str(e)}")

