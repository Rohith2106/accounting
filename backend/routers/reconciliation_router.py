"""Reconciliation router endpoints."""
from fastapi import APIRouter, HTTPException, File, UploadFile
import sys
from pathlib import Path
import csv
import io

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from backend.services.reconciliation_service import reconcile_transactions

router = APIRouter(prefix="/api/reconcile", tags=["Reconciliation"])


@router.post("/upload")
async def reconcile_upload(file: UploadFile = File(...)):
    """Upload bank CSV and reconcile with ledger."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    try:
        # Read CSV
        contents = await file.read()
        csv_text = contents.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(csv_text))
        bank_data = list(csv_reader)
        
        # Normalize column names (case-insensitive)
        normalized_data = []
        for row in bank_data:
            normalized_row = {}
            for key, value in row.items():
                key_lower = key.lower()
                if key_lower in ['date', 'vendor', 'amount', 'memo', 'description']:
                    normalized_row[key_lower] = value
                else:
                    normalized_row[key] = value
            normalized_data.append(normalized_row)
        
        # Convert amount to float
        for row in normalized_data:
            if 'amount' in row and row['amount']:
                try:
                    row['amount'] = float(str(row['amount']).replace(',', '').replace('$', ''))
                except (ValueError, AttributeError):
                    row['amount'] = 0.0
        
        result = reconcile_transactions(normalized_data)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reconciling: {str(e)}")

