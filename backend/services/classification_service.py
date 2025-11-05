"""Classification service using LLM."""
from typing import Optional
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


def classify_transaction(amount: Optional[float], vendor: Optional[str], date: Optional[str], notes: Optional[str]) -> str:
    """Classify transaction into accounting category using LLM."""
    if not LANGCHAIN_AVAILABLE or not GOOGLE_API_KEY:
        # Fallback: simple rule-based classification
        if not amount or amount <= 0:
            return "unknown"
        if vendor and any(word in vendor.lower() for word in ["restaurant", "food", "cafe", "dining"]):
            return "expense"
        if vendor and any(word in vendor.lower() for word in ["office", "supplies", "equipment"]):
            return "expense"
        if vendor and any(word in vendor.lower() for word in ["salary", "payroll", "wage"]):
            return "expense"
        return "expense"  # Default to expense
    
    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2
        )
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "Classify the transaction into accounting categories: "
                "asset, expense, liability, revenue, equity. "
                "Reply with ONLY the category name (e.g., 'expense', 'asset', etc.).",
            ),
            (
                "human",
                "Transaction: amount={amount}, vendor={vendor}, "
                "date={date}, notes={notes}",
            ),
        ])
        
        chain = LLMChain(prompt=prompt, llm=llm)
        response = chain.run({
            "amount": amount or 0.0,
            "vendor": vendor or "",
            "date": date or "",
            "notes": notes or "",
        })
        
        # Extract category from response
        category = response.strip().lower()
        valid_categories = ["asset", "expense", "liability", "revenue", "equity"]
        if category in valid_categories:
            return category
        return "expense"  # Default fallback
        
    except Exception as e:
        print(f"Classification error: {e}")
        return "expense"  # Default fallback

