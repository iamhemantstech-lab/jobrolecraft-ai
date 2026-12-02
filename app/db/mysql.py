from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

DATABASE_URL = settings.DATABASE_URL

engine = create_engine(
    DATABASE_URL, 
    pool_pre_ping=True # automatically tests stale MySQL connections before using them.
    )

LocalSession = sessionmaker(
    autoflush=False,
    autocommit=False,
    bind=engine
)

Base = declarative_base()

def get_mysqldb():
    db = LocalSession()
    try:
        yield db
    finally:
        db.close()