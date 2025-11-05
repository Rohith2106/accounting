"""Main FastAPI application."""
import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import PROJECT_ROOT
from backend.routers import (
    ocr_router,
    ledger_router,
    classification_router,
    posting_router,
    reconciliation_router,
    audit_router,
    chat_router,
    duplicates_router,
)

# Change to project root
os.chdir(PROJECT_ROOT)

# Create FastAPI app
app = FastAPI(title="Accounting OCR API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ocr_router.router)
app.include_router(ledger_router.router)
app.include_router(classification_router.router)
app.include_router(posting_router.router)
app.include_router(reconciliation_router.router)
app.include_router(audit_router.router)
app.include_router(chat_router.router)
app.include_router(duplicates_router.router)


@app.get("/")
async def root():
    return {"message": "Accounting OCR API", "status": "running"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
