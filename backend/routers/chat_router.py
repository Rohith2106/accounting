"""Chat router endpoints."""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.schemas import ChatRequest, ChatResponse
from backend.services.chat_service import chat_with_ledger

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with ledger using RAG."""
    try:
        response = chat_with_ledger(request.message)
        return ChatResponse(response=response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in chat: {str(e)}")

