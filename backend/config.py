"""Configuration and environment setup."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent

DB_PATH = PROJECT_ROOT / "accounting.sqlite3"
DATABASE_URL = f"sqlite:///{DB_PATH}"

TESSERACT_CMD = os.getenv("TESSERACT_CMD")

UPLOAD_DIR = PROJECT_ROOT / "_tmp_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

os.chdir(PROJECT_ROOT)

EMBEDDINGS_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
SIMILARITY_THRESHOLD = 0.85

