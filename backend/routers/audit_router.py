"""Audit router endpoints."""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.services.audit_service import generate_audit_summary

router = APIRouter(prefix="/api/audit", tags=["Audit"])


@router.post("")
async def audit():
    """Generate audit summary."""
    try:
        summary = generate_audit_summary()
        return {"summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating audit: {str(e)}")

