"""Chat service with RAG."""
from typing import List, Dict, Any, Optional
import warnings
import os
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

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
from backend.services.embedding_service import create_embedding, EMBEDDINGS_AVAILABLE
from sqlalchemy import select


def _ledger_text(row: LedgerEntry) -> str:
    """Create text representation of ledger entry."""
    amt = row.amount or 0.0
    vendor = row.vendor or ""
    dt = row.date.isoformat() if row.date else ""
    narr = row.narration or row.notes or row.raw_text or ""
    return f"amount={amt} vendor={vendor} date={dt} memo={narr}"


def chat_with_ledger(question: str) -> str:
    """Answer question about ledger using RAG."""
    # Get all ledger entries
    with get_db_session() as session:
        stmt = select(LedgerEntry)
        entries = session.execute(stmt).scalars().all()
    
    if not entries:
        return "No ledger entries found. Please add entries first."
    
    # Create context from similar entries
    texts = [_ledger_text(e) for e in entries]
    context_items = []
    
    if EMBEDDINGS_AVAILABLE:
        try:
            q_emb = create_embedding(question)
            if q_emb:
                text_embeddings = []
                for text in texts:
                    emb = create_embedding(text)
                    if emb:
                        text_embeddings.append(emb)
                    else:
                        text_embeddings.append(None)
                
                # Calculate similarities
                similarities = []
                for emb in text_embeddings:
                    if emb:
                        sim = float(cosine_similarity([q_emb], [emb])[0][0])
                        similarities.append(sim)
                    else:
                        similarities.append(0.0)
                
                # Get top 5 similar entries
                top_idx = np.argsort(-np.array(similarities))[:5].tolist()
                context_items = [texts[i] for i in top_idx if similarities[i] > 0.3]
        except Exception as e:
            print(f"RAG error: {e}")
    
    if not context_items:
        # Fallback: use recent entries
        context_items = texts[:5]
    
    context_str = "\n- ".join(context_items) if context_items else "No relevant entries found."
    
    if not LANGCHAIN_AVAILABLE or not GOOGLE_API_KEY:
        return f"Question: {question}\n\nRelevant entries:\n{context_str}\n\n(LLM not available - showing relevant entries only)"
    
    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2
        )
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an accounting assistant. Answer based only on the provided ledger context.\n"
                "If the answer isn't in the context, say you don't have that information.",
            ),
            (
                "human",
                "Context:\n{context}\n\nQuestion: {question}",
            ),
        ])
        
        chain = LLMChain(prompt=prompt, llm=llm)
        response = chain.run({
            "context": context_str,
            "question": question,
        })
        
        return response.strip()
        
    except Exception as e:
        print(f"Chat error: {e}")
        return f"Error: {str(e)}"

