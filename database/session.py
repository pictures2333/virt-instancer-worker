from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from core.config import settings
from model.model import Base

# engine
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={
        "check_same_thread": False,
        "timeout": 15,
    },
    pool_pre_ping=True
)
# session maker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# if not exists : create table
Base.metadata.create_all(bind=engine)

@contextmanager
def get_db():
    """
    Get a session
    """
    db = SessionLocal()
    db.execute(text("PRAGMA foreign_keys = ON"))
    try:
        yield db
    finally:
        db.close()