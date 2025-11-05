# Accounting Automation via LLM Agent

An intelligent accounting automation system with React frontend and FastAPI backend, powered by Google's Gemini models for reasoning and embeddings. It automates parsing, classification, ledger posting, reconciliation, and audit reporting with explainable outputs and RAG.

## Features
- Invoice/receipt parsing with OCR (images and PDFs)
- LLM-driven classification and journal entry suggestions (debit/credit)
- Vector embeddings with ChromaDB for retrieval-augmented generation (RAG)
- Reconciliation workflow and audit summaries
- React frontend with Vite for modern UI
- FastAPI backend with REST endpoints
- SQLite for storing transactions and journal entries

## Tech Stack

### Backend
- FastAPI + Uvicorn
- Python 3.10+
- Google Gemini (chat + embeddings)
- LangChain + ChromaDB
- Pandas, NumPy, scikit-learn
- SQLAlchemy (SQLite)
- Tesseract OCR and PDF support

### Frontend
- React 18
- Vite
- Modern CSS (no frameworks)

## Quickstart

### Backend Setup

1. Create a virtual environment in the backend directory (Windows PowerShell):
   ```powershell
   cd backend
   py -3.10 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Configure environment:
   - Copy `env.example` to `.env` in the **project root directory** (same level as `accounting_ai`, `backend`, and `frontend` folders).
   - Fill in your `GOOGLE_API_KEY` (required).
   - Ensure Tesseract is installed and available on PATH, or set `TESSERACT_CMD`.
   
   **Example .env file location:**
   ```
   Accounting/
   ├── .env              ← Place .env file here (project root)
   ├── accounting_ai/
   ├── backend/
   ├── frontend/
   └── env.example
   ```

4. Run the backend (from project root directory):
   
   **Option A: Using the startup script (Recommended)**
   ```powershell
   # From project root directory
   .\start_backend.bat
   ```
   
   **Option B: Manual activation**
   ```powershell
   # From project root directory
   backend\.venv\Scripts\activate
   python -m uvicorn backend.main:app --reload
   ```
   
   The API will be available at `http://localhost:8000`

   **Note:** You must run this command from the project root directory (where `accounting_ai` folder is), not from inside the `backend` folder.

### Frontend Setup

1. Navigate to frontend directory:
   ```powershell
   cd frontend
   ```

2. Install dependencies:
   ```powershell
   npm install
   ```

3. Run the development server:
   ```powershell
   npm run dev
   ```
   The frontend will be available at `http://localhost:5173`

### Running Both Services

You can run both services in separate terminals:

**Terminal 1 (Backend - from project root):**
```powershell
# Make sure you're in the Accounting directory (project root)
# Activate the venv first
backend\.venv\Scripts\activate
python -m uvicorn backend.main:app --reload

# Or use the startup script:
.\start_backend.bat
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm run dev
```

Then open `http://localhost:5173` in your browser.

## Environment Variables

Copy `.env.example` to `.env` and set:
- `GOOGLE_API_KEY`: Gemini API key (required)
- `MONGODB_URI`: MongoDB connection string (optional, not used in current version)
- `DB_NAME`: Database name (default: accounting_ai)
- `CHROMA_DIR`: Local directory for ChromaDB (default: ./.chroma)
- `TESSERACT_CMD`: Full path to `tesseract.exe` if not on PATH

## API Endpoints

- `GET /` - API root
- `GET /api/health` - Health check
- `POST /api/parse` - Parse uploaded file (image/PDF)
- `POST /api/classify` - Classify transaction
- `POST /api/post` - Propose journal entry
- `POST /api/ledger/save` - Save transaction to ledger
- `GET /api/ledger` - Get all ledger entries
- `DELETE /api/ledger/{id}` - Delete ledger entry
- `POST /api/reconcile` - Reconcile transactions
- `POST /api/reconcile/upload` - Upload bank CSV and reconcile
- `POST /api/audit` - Generate audit summary
- `POST /api/chat` - Chat with ledger using RAG
- `POST /api/duplicates/scan` - Scan for duplicate entries

## Directory Structure
```
Accounting/
├─ backend/
│  └─ main.py              # FastAPI application
├─ frontend/
│  ├─ src/
│  │  ├─ components/       # React components
│  │  ├─ App.jsx
│  │  ├─ main.jsx
│  │  └─ index.css
│  ├─ package.json
│  ├─ vite.config.js
│  └─ index.html
├─ accounting_ai/
│  ├─ agents/              # AI agents
│  ├─ services/            # Backend services
│  ├─ config/              # Configuration
│  └─ rag/                 # RAG pipeline
├─ requirements.txt
├─ README.md
└─ .env                    # (local, not committed)
```

## Notes
- The SQLite database file (`accounting.sqlite3`) is created automatically on first run.
- ChromaDB directory is created automatically on first run.
- For PDFs, `pdf2image` requires poppler; install it and set PATH on Windows if needed.
- The frontend proxies API requests to `http://localhost:8000` (configured in `vite.config.js`).

## License
MIT
