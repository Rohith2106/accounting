"""Audit service for generating summaries."""
from typing import List, Dict, Any, Optional
import warnings
import os

warnings.filterwarnings("ignore", message=".*torch.classes.*")
warnings.filterwarnings("ignore", category=RuntimeWarning, module="torch")

try:
    from langchain.prompts import ChatPromptTemplate
    from langchain.chains import LLMChain
    from langchain_google_genai import ChatGoogleGenerativeAI
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    ChatPromptTemplate = None
    LLMChain = None
    ChatGoogleGenerativeAI = None

from dotenv import load_dotenv
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

from backend.database import get_db_session
from backend.models import LedgerEntry
from sqlalchemy import select


def generate_audit_summary() -> str:
    """Generate audit summary of all ledger entries."""
    with get_db_session() as session:
        stmt = select(LedgerEntry).order_by(LedgerEntry.id.desc())
        entries = session.execute(stmt).scalars().all()
    
    if not entries:
        return "No ledger entries found."
    
    # Prepare summary data
    total_amount = sum(e.amount or 0 for e in entries)
    category_counts = {}
    vendor_counts = {}
    
    for entry in entries:
        if entry.category:
            category_counts[entry.category] = category_counts.get(entry.category, 0) + 1
        if entry.vendor:
            vendor_counts[entry.vendor] = vendor_counts.get(entry.vendor, 0) + 1
    
    summary_text = f"""Ledger Summary:
- Total Entries: {len(entries)}
- Total Amount: ${total_amount:.2f}
- Categories: {dict(category_counts)}
- Top Vendors: {dict(sorted(vendor_counts.items(), key=lambda x: x[1], reverse=True)[:5])}
"""
    
    if not LANGCHAIN_AVAILABLE or not GOOGLE_API_KEY:
        return summary_text
    
    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2
        )
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an accounting auditor. Generate a comprehensive audit summary "
                "of the ledger entries provided. Include key statistics, trends, and any anomalies.",
            ),
            (
                "human",
                "{summary_data}\n\nGenerate an audit summary:",
            ),
        ])
        
        chain = LLMChain(prompt=prompt, llm=llm)
        response = chain.run({"summary_data": summary_text})
        
        return response.strip()
        
    except Exception as e:
        print(f"Audit error: {e}")
        return summary_text

