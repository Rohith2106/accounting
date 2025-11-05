"""Journal entry posting service using LLM."""
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import warnings
import os
import json
import re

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


@dataclass
class JournalLine:
    """Journal entry line."""
    account: str
    debit: float
    credit: float


@dataclass
class JournalEntry:
    """Journal entry."""
    lines: List[JournalLine]
    narration: str


def propose_entry(amount: Optional[float], vendor: Optional[str], date: Optional[str], category: str, notes: Optional[str]) -> JournalEntry:
    """Propose journal entry using LLM."""
    if not LANGCHAIN_AVAILABLE or not GOOGLE_API_KEY:
        # Fallback: simple rule-based posting
        return _simple_posting(amount, category)
    
    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2
        )
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an accounting assistant. Propose a journal entry as JSON with fields: "
                "narration (string), lines (array of {account: string, debit: float, credit: float}). "
                "Ensure debits equal credits. Return ONLY valid JSON.",
            ),
            (
                "human",
                "Transaction: amount={amount}, vendor={vendor}, date={date}, category={category}, notes={notes}",
            ),
        ])
        
        chain = LLMChain(prompt=prompt, llm=llm)
        response = chain.run({
            "amount": amount or 0.0,
            "vendor": vendor or "",
            "date": date or "",
            "category": category,
            "notes": notes or "",
        })
        
        # Parse JSON response
        data = _parse_json(response)
        lines = []
        for line_data in data.get("lines", []):
            lines.append(JournalLine(
                account=line_data.get("account", "Unknown"),
                debit=float(line_data.get("debit", 0)),
                credit=float(line_data.get("credit", 0))
            ))
        
        # Ensure balance
        total_debit = sum(l.debit for l in lines)
        total_credit = sum(l.credit for l in lines)
        if abs(total_debit - total_credit) > 0.01:
            return _simple_posting(amount, category)
        
        return JournalEntry(
            lines=lines,
            narration=data.get("narration", f"Transaction with {vendor or 'vendor'}")
        )
        
    except Exception as e:
        print(f"Posting error: {e}")
        return _simple_posting(amount, category)


def _simple_posting(amount: Optional[float], category: str) -> JournalEntry:
    """Simple rule-based journal entry."""
    if not amount or amount <= 0:
        amount = 0.0
    
    category_lower = category.lower()
    
    if category_lower == "expense":
        return JournalEntry(
            lines=[
                JournalLine(account="Expense Account", debit=amount, credit=0.0),
                JournalLine(account="Cash", debit=0.0, credit=amount),
            ],
            narration=f"Expense transaction - {category}"
        )
    elif category_lower == "asset":
        return JournalEntry(
            lines=[
                JournalLine(account="Asset Account", debit=amount, credit=0.0),
                JournalLine(account="Cash", debit=0.0, credit=amount),
            ],
            narration=f"Asset transaction - {category}"
        )
    else:
        # Default: expense
        return JournalEntry(
            lines=[
                JournalLine(account="Expense Account", debit=amount, credit=0.0),
                JournalLine(account="Cash", debit=0.0, credit=amount),
            ],
            narration=f"Transaction - {category}"
        )


def _parse_json(text: str) -> Dict[str, Any]:
    """Parse JSON from LLM response."""
    try:
        return json.loads(text)
    except Exception:
        # Try to extract JSON from text
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                pass
        return {"narration": "Transaction", "lines": []}

