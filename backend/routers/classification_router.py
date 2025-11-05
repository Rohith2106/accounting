"""Classification router endpoints."""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.schemas import ClassifyRequest, ClassifyResponse
from backend.services.classification_service import classify_transaction

router = APIRouter(prefix="/api/classify", tags=["Classification"])


@router.post("", response_model=ClassifyResponse)
async def classify(request: ClassifyRequest):
    """Classify transaction into accounting category."""
    try:
        category = classify_transaction(
            amount=request.amount,
            vendor=request.vendor,
            date=request.date,
            notes=request.notes
        )
        return ClassifyResponse(category=category)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error classifying transaction: {str(e)}")

