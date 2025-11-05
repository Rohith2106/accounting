import json
import warnings
import os
from pathlib import Path
from typing import List, Dict, Any

# Suppress torch warnings before any torch imports
warnings.filterwarnings("ignore", message=".*torch.classes.*")
warnings.filterwarnings("ignore", message=".*Examining the path of torch.classes.*")
warnings.filterwarnings("ignore", category=RuntimeWarning, module="torch")
warnings.filterwarnings("ignore", category=RuntimeWarning, message=".*torch.*")
# Suppress specific torch path warnings
os.environ.setdefault("PYTHONWARNINGS", "ignore::RuntimeWarning")

import pandas as pd
import streamlit as st

from accounting_ai.agents import (
    ParsingAgent,
    ClassificationAgent,
    PostingAgent,
    ReconciliationAgent,
    AuditAgent,
    DuplicateDetectionAgent,
)
from accounting_ai.rag import RagPipeline
from accounting_ai.services.sql import SqlService, LedgerEntry
from accounting_ai.services.embeddings import LocalEmbeddings
from accounting_ai.services import get_gemini_chat_model
from accounting_ai.config import get_settings
from langchain.prompts import ChatPromptTemplate



st.set_page_config(page_title="Accounting AI", layout="wide")



def _init_state() -> None:
    st.session_state.setdefault("parsed", [])
    st.session_state.setdefault("classified", [])
    st.session_state.setdefault("journal", [])
    st.session_state.setdefault("bank", [])
    st.session_state.setdefault("recon", None)
    st.session_state.setdefault("chat_msgs", [])
    # initialize local SQLite once
    if "sql" not in st.session_state:
        sql = SqlService.from_default()
        sql.init()
        st.session_state["sql"] = sql



def view_settings() -> None:
    st.subheader("Environment")
    try:
        settings = get_settings()
        st.json(
            {
                "DB_NAME": settings.db_name,
                "CHROMA_DIR": settings.chroma_dir,
                "TESSERACT_CMD": settings.tesseract_cmd,
            }
        )
    except Exception as e:
        st.error(str(e))



def view_upload_parse() -> None:
    st.subheader("Upload Invoice/Receipt/PDF")
    upload = st.file_uploader("Upload file", type=["png", "jpg", "jpeg", "pdf"])
    if upload:
        tmp_path = Path("_tmp_upload_" + upload.name)
        with open(tmp_path, "wb") as f:
            f.write(upload.getbuffer())

        agent = ParsingAgent()
        with st.spinner("Running OCR and parsing..."):
            parsed = agent.parse_file(tmp_path)
        st.success("Parsed")
        st.code(parsed.raw_text[:2000])
        st.session_state.parsed.append(
            {
                "amount": parsed.amount,
                "vendor": parsed.vendor,
                "date": parsed.date,
                "notes": parsed.raw_text[:5000],
            }
        )
        st.dataframe(pd.DataFrame(st.session_state.parsed))


def view_classify_post() -> None:
    st.subheader("Classify & Post")
    if not st.session_state.parsed:
        st.info("Upload and parse a document first.")
        return

    clf = ClassificationAgent()
    post = PostingAgent()

    for idx, txn in enumerate(st.session_state.parsed):
        col1, col2 = st.columns([2, 1])
        with col1:
            st.write(f"Parsed Transaction #{idx + 1}")
            st.json(txn)
        with col2:
            if st.button(f"Classify #{idx + 1}"):
                with st.spinner("Classifying..."):
                    c = clf.classify(txn["amount"], txn["vendor"], txn["date"], txn["notes"])
                st.success(f"Category: {c.category}")
                st.session_state.classified.append({**txn, "category": c.category})

    if st.session_state.classified:
        st.divider()
        st.write("Propose Journal Entries")
        for idx, txn in enumerate(st.session_state.classified):
            if st.button(f"Post #{idx + 1}"):
                with st.spinner("Posting..."):
                    entry = post.propose_entry(
                        txn["amount"],
                        txn["vendor"],
                        txn["date"],
                        txn["category"],
                        txn["notes"],
                    )
                st.json({"lines": [l.__dict__ for l in entry.lines], "narration": entry.narration})
                st.session_state.journal.append(
                    {
                        "txn": txn,
                        "entry": {
                            "lines": [l.__dict__ for l in entry.lines],
                            "narration": entry.narration,
                        },
                    }
                )
                # Check for duplicates before saving
                sql: SqlService = st.session_state["sql"]
                emb = LocalEmbeddings()
                is_duplicate = False
                duplicate_entry = None
                duplicate_score = 0.0
                
                with sql.session_scope() as s:
                    existing_rows: List[LedgerEntry] = s.query(LedgerEntry).all()  # type: ignore
                    if existing_rows:
                        # Create text representation of new entry
                        new_text = f"amount={txn.get('amount') or 0.0} vendor={txn.get('vendor') or ''} date={txn.get('date') or ''} memo={entry.narration}"
                        existing_texts = [
                            f"amount={r.amount or 0.0} vendor={r.vendor or ''} date={r.date.isoformat() if r.date else ''} memo={r.narration or ''}"
                            for r in existing_rows
                        ]
                        
                        # Vector similarity check
                        import numpy as np
                        from sklearn.metrics.pairwise import cosine_similarity
                        from rapidfuzz import fuzz
                        
                        Q = np.array(emb.embed_documents([new_text]))
                        E = np.array(emb.embed_documents(existing_texts))
                        sims = cosine_similarity(Q, E)[0]
                        
                        # Check each existing entry
                        for idx, existing_row in enumerate(existing_rows):
                            # Amount match
                            if abs((txn.get("amount") or 0.0) - (existing_row.amount or 0.0)) > 0.01:
                                continue
                            
                            # Vendor fuzzy match
                            vendor_sim = fuzz.token_set_ratio(
                                (txn.get("vendor") or "").lower(),
                                (existing_row.vendor or "").lower()
                            ) / 100.0
                            
                            # Combine embedding similarity and vendor match
                            combined_score = max(float(sims[idx]), vendor_sim)
                            
                            if combined_score >= 0.85:  # Threshold for duplicate
                                is_duplicate = True
                                duplicate_entry = existing_row
                                duplicate_score = combined_score
                                break
                
                if is_duplicate and duplicate_entry:
                    st.warning(f"⚠️ Potential duplicate detected! Similarity: {duplicate_score:.1%}")
                    st.write("**Existing Entry:**")
                    st.write(f"ID: {duplicate_entry.id} | Date: {duplicate_entry.date or 'N/A'} | Vendor: {duplicate_entry.vendor or 'N/A'} | Amount: ${duplicate_entry.amount or 0:.2f}")
                    st.write("**New Entry:**")
                    st.write(f"Date: {txn.get('date') or 'N/A'} | Vendor: {txn.get('vendor') or 'N/A'} | Amount: ${txn.get('amount') or 0:.2f}")
                    
                    if st.button(f"Save Anyway (Skip Duplicate Check)", key=f"force_save_{idx}"):
                        # User chose to save anyway
                        with sql.session_scope() as s:
                            date_val = None
                            if txn.get("date"):
                                try:
                                    if isinstance(txn["date"], str):
                                        from datetime import datetime
                                        date_val = datetime.fromisoformat(txn["date"].replace("Z", "+00:00")).date()
                                    else:
                                        date_val = pd.to_datetime(txn["date"]).date()
                                except Exception:
                                    try:
                                        date_val = pd.to_datetime(txn["date"]).date()
                                    except Exception:
                                        pass
                            
                            row = LedgerEntry(
                                date=date_val,
                                vendor=txn.get("vendor"),
                                category=txn.get("category"),
                                notes=(txn.get("notes") or None),
                                amount=txn.get("amount"),
                                narration=entry.narration,
                                lines=[l.__dict__ for l in entry.lines],
                            )
                            s.add(row)
                        st.success("Entry saved (duplicate check skipped)")
                        st.rerun()
                else:
                    # No duplicate found, save normally
                    with sql.session_scope() as s:
                        # Parse date string to date object if present
                        date_val = None
                        if txn.get("date"):
                            try:
                                # If already ISO format string, parse directly
                                if isinstance(txn["date"], str):
                                    from datetime import datetime
                                    date_val = datetime.fromisoformat(txn["date"].replace("Z", "+00:00")).date()
                                else:
                                    date_val = pd.to_datetime(txn["date"]).date()
                            except Exception:
                                try:
                                    date_val = pd.to_datetime(txn["date"]).date()
                                except Exception:
                                    pass  # Leave as None if parsing fails
                        
                        row = LedgerEntry(
                            date=date_val,
                            vendor=txn.get("vendor"),
                            category=txn.get("category"),
                            notes=(txn.get("notes") or None),
                            amount=txn.get("amount"),
                            narration=entry.narration,
                            lines=[l.__dict__ for l in entry.lines],
                        )
                        s.add(row)
                    st.success("Entry saved to ledger")

    if st.session_state.journal:
        st.subheader("Journal Entries")
        rows = []
        for j in st.session_state.journal:
            for line in j["entry"]["lines"]:
                rows.append(
                    {
                        "vendor": j["txn"]["vendor"],
                        "account": line["account"],
                        "debit": line["debit"],
                        "credit": line["credit"],
                    }
                )
        st.dataframe(pd.DataFrame(rows))



def view_reconcile() -> None:
    st.subheader("Reconciliation")
    st.write("Upload bank CSV with columns: date,vendor,amount,memo")
    bank_file = st.file_uploader("Bank CSV", type=["csv"], key="bank_csv")
    if bank_file:
        df = pd.read_csv(bank_file)
        st.session_state.bank = df.to_dict(orient="records")
        st.dataframe(df)

    if not st.session_state.journal or not st.session_state.bank:
        st.info("Need journal entries and bank data.")
        return

    rec = ReconciliationAgent()
    ledger_txns = [
        {
            "date": j["txn"]["date"],
            "vendor": j["txn"].get("vendor"),
            "amount": j["txn"].get("amount"),
            "memo": j["entry"].get("narration"),
        }
        for j in st.session_state.journal
    ]

    if st.button("Run Reconciliation"):
        with st.spinner("Reconciling..."):
            res = rec.reconcile(ledger_txns, st.session_state.bank)
            st.session_state.recon = {
                "matched": res.matched,
                "unmatched_ledger": res.unmatched_ledger,
                "unmatched_bank": res.unmatched_bank,
            }
        st.success("Reconciliation complete")

    if st.session_state.recon:
        st.write("Matched")
        st.json(st.session_state.recon["matched"][:20])
        st.write("Unmatched Ledger")
        st.json(st.session_state.recon["unmatched_ledger"][:20])
        st.write("Unmatched Bank")
        st.json(st.session_state.recon["unmatched_bank"][:20])



def view_audit() -> None:
    st.subheader("Audit Report")
    if not st.session_state.journal:
        st.info("Need journal entries first.")
        return
    agent = AuditAgent()
    recon_summary = st.session_state.recon or {}
    if st.button("Generate Audit Summary"):
        with st.spinner("Summarizing..."):
            text = agent.summarize(st.session_state.journal, recon_summary)
            st.markdown(text)



def _ledger_text(row: LedgerEntry) -> str:
    amt = row.amount or 0.0
    vendor = row.vendor or ""
    dt = row.date.isoformat() if row.date else ""
    narr = row.narration or ""
    return f"amount={amt} vendor={vendor} date={dt} memo={narr}"


def view_chat() -> None:
    st.subheader("Chat with your Ledger")
    sql: SqlService = st.session_state["sql"]
    emb = LocalEmbeddings()
    llm = get_gemini_chat_model()

    # conversation display
    for role, msg in st.session_state["chat_msgs"]:
        if role == "user":
            st.markdown(f"**You:** {msg}")
        else:
            st.markdown(f"**Assistant:** {msg}")

    q = st.text_input("Ask a question about your ledger")
    if st.button("Send") and q.strip():
        st.session_state["chat_msgs"].append(("user", q))

        # Retrieve top-k similar ledger entries as context
        with sql.session_scope() as s:
            rows: List[LedgerEntry] = s.query(LedgerEntry).all()  # type: ignore
        texts = [_ledger_text(r) for r in rows]
        if texts:
            import numpy as np
            from sklearn.metrics.pairwise import cosine_similarity

            Q = np.array(emb.embed_documents([q]))
            E = np.array(emb.embed_documents(texts))
            sims = cosine_similarity(Q, E)[0]
            top_idx = np.argsort(-sims)[:5].tolist()
            context_items = [texts[i] for i in top_idx]
        else:
            context_items = []

        context_str = "\n- ".join(context_items) if context_items else "No ledger entries found."
        
        prompt_template = ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an accounting assistant. Answer based only on the provided ledger context.\n"
                "If the answer isn't in the context, say you don't have that information.",
            ),
            ("human", "Context:\n{context}\n\nQuestion: {question}"),
        ])
        
        with st.spinner("Thinking..."):
            try:
                prompt = prompt_template.format_messages(context=context_str, question=q)
                response = llm.invoke(prompt)
                # Handle both string and message responses
                if hasattr(response, 'content'):
                    answer = response.content
                else:
                    answer = str(response)
            except Exception as e:
                answer = f"Error: {str(e)}"
        st.session_state["chat_msgs"].append(("assistant", answer))
        st.rerun()


def view_duplicates() -> None:
    st.subheader("Find Duplicate Entries")
    sql: SqlService = st.session_state["sql"]
    
    col1, col2, col3 = st.columns(3)
    with col1:
        sim_threshold = st.slider("Similarity Threshold", 0.7, 1.0, 0.85, 0.01)
    with col2:
        amount_tolerance = st.slider("Amount Tolerance ($)", 0.0, 1.0, 0.01, 0.01)
    with col3:
        max_days = st.slider("Max Days Apart", 0, 30, 7)
    
    if st.button("Scan for Duplicates", type="primary"):
        with st.spinner("Analyzing ledger entries with vector search..."):
            dup_agent = DuplicateDetectionAgent()
            duplicates = dup_agent.find_duplicates(
                sql, 
                sim_threshold=sim_threshold,
                amount_tolerance=amount_tolerance,
                max_days_apart=max_days
            )
            st.session_state["duplicates"] = duplicates
    
    if "duplicates" in st.session_state and st.session_state["duplicates"]:
        dup_list = st.session_state["duplicates"]
        st.success(f"Found {len(dup_list)} potential duplicate pair(s)")
        
        # Load all entries for display
        with sql.session_scope() as s:
            all_entries: List[LedgerEntry] = s.query(LedgerEntry).all()  # type: ignore
            entry_map = {e.id: e for e in all_entries}
        
        for idx, dup in enumerate(dup_list):
            with st.expander(f"Duplicate Pair #{idx + 1} - Similarity: {dup.score:.1%} ({dup.reason})"):
                left = entry_map.get(dup.left_id)
                right = entry_map.get(dup.right_id)
                
                if left and right:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Entry 1 (ID: {})**".format(dup.left_id))
                        st.write(f"Date: {left.date or 'N/A'}")
                        st.write(f"Vendor: {left.vendor or 'N/A'}")
                        st.write(f"Amount: ${left.amount or 0:.2f}")
                        st.write(f"Narration: {left.narration or 'N/A'}")
                        if st.button(f"Delete Entry {dup.left_id}", key=f"del_left_{dup.left_id}"):
                            with sql.session_scope() as sess:
                                entry = sess.query(LedgerEntry).filter(LedgerEntry.id == dup.left_id).first()
                                if entry:
                                    sess.delete(entry)
                            st.success("Deleted!")
                            st.rerun()
                    
                    with col2:
                        st.write("**Entry 2 (ID: {})**".format(dup.right_id))
                        st.write(f"Date: {right.date or 'N/A'}")
                        st.write(f"Vendor: {right.vendor or 'N/A'}")
                        st.write(f"Amount: ${right.amount or 0:.2f}")
                        st.write(f"Narration: {right.narration or 'N/A'}")
                        if st.button(f"Delete Entry {dup.right_id}", key=f"del_right_{dup.right_id}"):
                            with sql.session_scope() as sess:
                                entry = sess.query(LedgerEntry).filter(LedgerEntry.id == dup.right_id).first()
                                if entry:
                                    sess.delete(entry)
                            st.success("Deleted!")
                            st.rerun()
    elif "duplicates" in st.session_state:
        st.info("No duplicates found. Try lowering the similarity threshold.")
    else:
        st.info("Click 'Scan for Duplicates' to analyze your ledger entries.")


def main() -> None:
    _init_state()
    st.title("Accounting Automation via LLM Agent")
    page = st.sidebar.radio(
        "Navigate",
        ["Upload & Parse", "Classify & Post", "Reconcile", "Audit", "Find Duplicates", "Chat", "Settings"],
        index=0,
    )

    if page == "Upload & Parse":
        view_upload_parse()
    elif page == "Classify & Post":
        view_classify_post()
    elif page == "Reconcile":
        view_reconcile()
    elif page == "Audit":
        view_audit()
    elif page == "Find Duplicates":
        view_duplicates()
    elif page == "Chat":
        view_chat()
    else:
        view_settings()


if __name__ == "__main__":
    main()
