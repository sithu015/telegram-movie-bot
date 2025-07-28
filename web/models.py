from sqlalchemy import create_engine, Column, Integer, String, BigInteger, DateTime, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import DATABASE_URL
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

class Movie(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    description = Column(String)
    telegram_file_id = Column(String, unique=True)
    original_url = Column(String)
    file_size = Column(BigInteger)
    uploader_id = Column(BigInteger)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Movie(title='{self.title}')>"

    @staticmethod
    def search_by_title(session, query):
        """Searches for movies with a similar title (case-insensitive)."""
        try:
            return session.query(Movie).filter(func.lower(Movie.title).like(f"%{query.lower()}%")).all()
        except Exception as e:
            logger.error(f"Error searching movies: {e}")
            return []

# Create database engine and session
try:
    engine = create_engine(DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error(f"Error creating database engine: {e}")
    raise