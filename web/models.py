from sqlalchemy import create_engine, Column, Integer, String, BigInteger, DateTime, func, Boolean, Text, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import DATABASE_URL
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String(50), unique=True, index=True)
    username = Column(String(100))
    email = Column(String(255), unique=True, index=True)
    hashed_password = Column(String(255))
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

    def __repr__(self):
        return f"<User(username='{self.username}')>"

class Movie(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    tmdb_id = Column(Integer, unique=True, index=True, nullable=True)
    title = Column(String(255), nullable=False, index=True)
    title_my = Column(String(255))  # မြန်မာ ခေါင်းစဉ်
    description = Column(Text)
    description_my = Column(Text)  # မြန်မာ အကျဉ်းချုပ်
    telegram_file_id = Column(String, unique=True)
    original_url = Column(String)
    poster_path = Column(String(255))
    backdrop_path = Column(String(255))
    release_date = Column(DateTime)
    vote_average = Column(Float)
    vote_count = Column(Integer)
    file_size = Column(BigInteger)
    uploader_id = Column(BigInteger)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Movie(title='{self.title}')>"

    @staticmethod
    def search_by_title(session, query):
        """Searches for movies with a similar title (case-insensitive)."""
        try:
            return session.query(Movie).filter(
                func.lower(Movie.title).like(f"%{query.lower()}%")
            ).all()
        except Exception as e:
            logger.error(f"Error searching movies: {e}")
            return []

class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    query = Column(String(255))
    results_count = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<SearchHistory(query='{self.query}')>"

# Create database engine and session
try:
    engine = create_engine(DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error(f"Error creating database engine: {e}")
    raise