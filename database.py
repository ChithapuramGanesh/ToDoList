import logging
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config import DATABASE_URL

logger = logging.getLogger("database")

engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False}  # Needed for SQLite and multithreaded Streamlit apps
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

@contextmanager
def get_db():
    """
    Context manager to ensure database sessions are cleaned up properly
    after transactions, avoiding database locks.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        logger.error(f"Database transaction error: {str(e)}")
        raise e
    finally:
        db.close()

def init_db():
    """
    Initializes the database schema by creating all tables.
    """
    logger.info("Initializing database schema...")
    try:
        import models  # Must import models here to ensure they are registered with Base.metadata
        Base.metadata.create_all(bind=engine)
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database schema: {str(e)}")
        raise e
