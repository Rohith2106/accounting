"""OCR router endpoints."""
from fastapi import APIRouter, File, UploadFile, HTTPException
from pathlib import Path
from datetime import datetime
import shutil
import sys

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.config import UPLOAD_DIR
from backend.schemas import OCRResult
from backend.services.ocr_service import extract_text_from_image, extract_text_from_pdf
from backend.services.parser_service import extract_vendor, extract_date, extract_amount

router = APIRouter(prefix="/api/parse", tags=["OCR"])


@router.post("", response_model=OCRResult)
async def extract_ocr_data(file: UploadFile = File(...)):
    """
    Extract vendor, date, and amount from uploaded receipt/image.
    Supports PNG, JPG, JPEG, and PDF files.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in [".png", ".jpg", ".jpeg", ".pdf"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Supported: PNG, JPG, JPEG, PDF"
        )
    
    # Save uploaded file temporarily
    temp_path = UPLOAD_DIR / f"upload_{datetime.now().timestamp()}{file_ext}"
    
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Extract text based on file type
        if file_ext == ".pdf":
            raw_text = extract_text_from_pdf(str(temp_path))
        else:
            raw_text = extract_text_from_image(str(temp_path))
        
        # Extract structured data
        vendor = extract_vendor(raw_text)
        date = extract_date(raw_text)
        amount = extract_amount(raw_text)
        
        return OCRResult(
            raw_text=raw_text[:2000],  # Limit response size
            vendor=vendor,
            date=date,
            amount=amount,
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    finally:
        # Clean up temp file
        if temp_path.exists():
            temp_path.unlink()

