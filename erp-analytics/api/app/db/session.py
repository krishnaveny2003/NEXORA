from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from api.app.config import get_settings

engine = create_engine(get_settings().analytics_database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
