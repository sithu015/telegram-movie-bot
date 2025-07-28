from sqlalchemy import create_engine, Column, Integer, String, BigInteger, DateTime, func, Boolean, Text, Float, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from config import DATABASE_URL
import logging
from datetime import datetime
import uuid

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, index=True)
    telegram_id = Column(String(50), unique=True, index=True)
    username = Column(String(100), index=True)
    email = Column(String(255), unique=True, index=True)
    hashed_password = Column(String(255))
    is_active = Column(Boolean, default=True, index=True)
    is_admin = Column(Boolean, default=False, index=True)
    is_premium = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_login = Column(DateTime, index=True)
    preferences = Column(JSONB, default={})
    
    # Relationships
    movies = relationship("Movie", back_populates="uploader")
    search_history = relationship("SearchHistory", back_populates="user")
    ratings = relationship("MovieRating", back_populates="user")
    watchlist = relationship("Watchlist", back_populates="user")

    def __repr__(self):
        return f"<User(username='{self.username}')>"

class Movie(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, index=True)
    tmdb_id = Column(Integer, unique=True, index=True, nullable=True)
    title = Column(String(255), nullable=False, index=True)
    title_my = Column(String(255), index=True)  # မြန်မာ ခေါင်းစဉ်
    original_title = Column(String(255), index=True)
    description = Column(Text)
    description_my = Column(Text)  # မြန်မာ အကျဉ်းချုပ်
    overview = Column(Text)
    overview_my = Column(Text)
    telegram_file_id = Column(String, unique=True, index=True)
    original_url = Column(String)
    poster_path = Column(String(255))
    backdrop_path = Column(String(255))
    release_date = Column(DateTime, index=True)
    vote_average = Column(Float, index=True)
    vote_count = Column(Integer, default=0)
    popularity = Column(Float, default=0.0, index=True)
    runtime = Column(Integer)  # minutes
    file_size = Column(BigInteger)
    file_path = Column(String(500))
    quality = Column(String(50))  # 720p, 1080p, 4K
    language = Column(String(10), default='en')
    subtitles = Column(JSONB, default=[])  # Available subtitle languages
    genres = Column(JSONB, default=[])
    cast = Column(JSONB, default=[])
    director = Column(String(255))
    production_company = Column(String(255))
    budget = Column(BigInteger)
    revenue = Column(BigInteger)
    status = Column(String(50), default='available')  # available, processing, error
    uploader_id = Column(BigInteger, ForeignKey('users.id'), index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    uploader = relationship("User", back_populates="movies")
    ratings = relationship("MovieRating", back_populates="movie")
    watchlist_items = relationship("Watchlist", back_populates="movie")
    downloads = relationship("DownloadHistory", back_populates="movie")

    def __repr__(self):
        return f"<Movie(title='{self.title}')>"

    @staticmethod
    def search_by_title(session, query):
        """Enhanced search with multiple criteria"""
        try:
            return session.query(Movie).filter(
                func.lower(Movie.title).like(f"%{query.lower()}%") |
                func.lower(Movie.title_my).like(f"%{query.lower()}%") |
                func.lower(Movie.original_title).like(f"%{query.lower()}%")
            ).order_by(Movie.popularity.desc(), Movie.vote_average.desc()).all()
        except Exception as e:
            logger.error(f"Error searching movies: {e}")
            return []

class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), index=True)
    query = Column(String(255), index=True)
    results_count = Column(Integer)
    filters = Column(JSONB, default={})  # Search filters used
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="search_history")

    def __repr__(self):
        return f"<SearchHistory(query='{self.query}')>"

class MovieRating(Base):
    __tablename__ = "movie_ratings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), index=True)
    movie_id = Column(Integer, ForeignKey('movies.id'), index=True)
    rating = Column(Float, nullable=False)  # 1-10 scale
    review = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="ratings")
    movie = relationship("Movie", back_populates="ratings")

    def __repr__(self):
        return f"<MovieRating(user_id={self.user_id}, movie_id={self.movie_id}, rating={self.rating})>"

class Watchlist(Base):
    __tablename__ = "watchlist"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), index=True)
    movie_id = Column(Integer, ForeignKey('movies.id'), index=True)
    added_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="watchlist")
    movie = relationship("Movie", back_populates="watchlist_items")

    def __repr__(self):
        return f"<Watchlist(user_id={self.user_id}, movie_id={self.movie_id})>"

class DownloadHistory(Base):
    __tablename__ = "download_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), index=True)
    movie_id = Column(Integer, ForeignKey('movies.id'), index=True)
    download_url = Column(String(500))
    file_path = Column(String(500))
    file_size = Column(BigInteger)
    download_speed = Column(Float)
    status = Column(String(50), default='pending')  # pending, downloading, completed, failed
    progress = Column(Float, default=0.0)
    started_at = Column(DateTime, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime)
    
    # Relationships
    movie = relationship("Movie", back_populates="downloads")

    def __repr__(self):
        return f"<DownloadHistory(user_id={self.user_id}, movie_id={self.movie_id}, status={self.status})>"

class SystemLog(Base):
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), index=True)  # INFO, WARNING, ERROR, DEBUG
    message = Column(Text)
    source = Column(String(100))  # bot, web, api, downloader
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    metadata = Column(JSONB, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<SystemLog(level='{self.level}', source='{self.source}')>"

# Create indexes for better performance
Index('idx_movies_title_search', Movie.title, Movie.title_my, Movie.original_title)
Index('idx_movies_popularity_vote', Movie.popularity, Movie.vote_average)
Index('idx_movies_release_date', Movie.release_date)
Index('idx_users_telegram', User.telegram_id)
Index('idx_ratings_user_movie', MovieRating.user_id, MovieRating.movie_id)
Index('idx_watchlist_user_movie', Watchlist.user_id, Watchlist.movie_id)

# Create database engine and session
try:
    engine = create_engine(DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error(f"Error creating database engine: {e}")
    raise 