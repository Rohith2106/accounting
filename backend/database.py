"""Database connection and session management."""
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from pathlib import Path

from backend.config import DATABASE_URL
from backend.models import Base


engine = create_engine(DATABASE_URL, echo=False)

def migrate_database():
    """Add missing columns to existing database."""
    db_path = Path(DATABASE_URL.replace("sqlite:///", ""))
    if not db_path.exists():
        Base.metadata.create_all(engine)
        return
    
    inspector = inspect(engine)
    if "ledger_entries" not in inspector.get_table_names():
        Base.metadata.create_all(engine)
        return
    
    columns = {col["name"] for col in inspector.get_columns("ledger_entries")}
    required_columns = {
        "id", "date", "vendor", "category", "amount", "raw_text",
        "notes", "narration", "lines", "embedding"
    }
    
    missing_columns = required_columns - columns
    
    if missing_columns:
        with engine.connect() as conn:
            if "category" not in columns:
                conn.execute(text("ALTER TABLE ledger_entries ADD COLUMN category VARCHAR(255)"))
            if "raw_text" not in columns:
                conn.execute(text("ALTER TABLE ledger_entries ADD COLUMN raw_text VARCHAR(5000)"))
            if "notes" not in columns:
                conn.execute(text("ALTER TABLE ledger_entries ADD COLUMN notes VARCHAR(5000)"))
            if "narration" not in columns:
                conn.execute(text("ALTER TABLE ledger_entries ADD COLUMN narration VARCHAR(1024)"))
            if "lines" not in columns:
                conn.execute(text("ALTER TABLE ledger_entries ADD COLUMN lines JSON"))
            if "embedding" not in columns:
                conn.execute(text("ALTER TABLE ledger_entries ADD COLUMN embedding JSON"))
            conn.commit()

migrate_database()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@contextmanager
def get_db_session():
    """Provide a database session context."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

