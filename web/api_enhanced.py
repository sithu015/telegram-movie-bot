from fastapi import FastAPI, Depends, HTTPException, status, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, or_
from web.models_enhanced import SessionLocal, Movie, User, SearchHistory, MovieRating, Watchlist, DownloadHistory, SystemLog
from config import ADMIN_USERNAME, ADMIN_PASSWORD, WEB_APP_HOST, WEB_APP_PORT, FRONTEND_URL, SECRET_KEY
import hashlib
import os
import logging
import redis
import json
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import httpx
from web.utils.tmdb import tmdb_client
from web.utils.auth import create_access_token, verify_token, get_current_user
from web.utils.cache import redis_client
from web.utils.rate_limiter import rate_limit

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Movie Bot API",
    description="Enhanced Telegram Movie Bot Web API",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Security middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "your-domain.com"]
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Enhanced API Routes
@app.get("/api/health")
async def health_check():
    """Enhanced health check with system status"""
    try:
        # Check database connection
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        
        # Check Redis connection
        redis_client.ping()
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "2.0.0",
            "services": {
                "database": "connected",
                "redis": "connected",
                "tmdb": "available"
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

@app.get("/api/movies", response_class=JSONResponse)
@rate_limit(max_requests=100, window_seconds=60)
async def get_movies(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    genre: Optional[str] = Query(None),
    year: Optional[int] = Query(None),
    min_rating: Optional[float] = Query(None, ge=0, le=10),
    sort_by: str = Query("popularity", regex="^(popularity|rating|date|title)$"),
    db: Session = Depends(get_db)
):
    """Enhanced movie listing with filters and pagination"""
    try:
        # Try to get from cache first
        cache_key = f"movies:{skip}:{limit}:{search}:{genre}:{year}:{min_rating}:{sort_by}"
        cached_result = redis_client.get(cache_key)
        if cached_result:
            return json.loads(cached_result)
        
        query = db.query(Movie)
        
        # Apply filters
        if search:
            query = query.filter(
                or_(
                    func.lower(Movie.title).like(f"%{search.lower()}%"),
                    func.lower(Movie.title_my).like(f"%{search.lower()}%"),
                    func.lower(Movie.original_title).like(f"%{search.lower()}%")
                )
            )
        
        if genre:
            query = query.filter(Movie.genres.contains([genre]))
        
        if year:
            query = query.filter(
                func.extract('year', Movie.release_date) == year
            )
        
        if min_rating:
            query = query.filter(Movie.vote_average >= min_rating)
        
        # Apply sorting
        if sort_by == "popularity":
            query = query.order_by(desc(Movie.popularity))
        elif sort_by == "rating":
            query = query.order_by(desc(Movie.vote_average))
        elif sort_by == "date":
            query = query.order_by(desc(Movie.release_date))
        elif sort_by == "title":
            query = query.order_by(Movie.title)
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        movies = query.offset(skip).limit(limit).all()
        
        result = {
            "movies": [
                {
                    "id": movie.id,
                    "uuid": str(movie.uuid),
                    "title": movie.title,
                    "title_my": movie.title_my,
                    "original_title": movie.original_title,
                    "description": movie.description,
                    "description_my": movie.description_my,
                    "overview": movie.overview,
                    "overview_my": movie.overview_my,
                    "poster_path": movie.poster_path,
                    "backdrop_path": movie.backdrop_path,
                    "vote_average": movie.vote_average,
                    "vote_count": movie.vote_count,
                    "popularity": movie.popularity,
                    "runtime": movie.runtime,
                    "release_date": movie.release_date.isoformat() if movie.release_date else None,
                    "genres": movie.genres,
                    "quality": movie.quality,
                    "language": movie.language,
                    "status": movie.status,
                    "created_at": movie.created_at.isoformat() if movie.created_at else None
                }
                for movie in movies
            ],
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total,
                "has_more": skip + limit < total
            }
        }
        
        # Cache the result for 5 minutes
        redis_client.setex(cache_key, 300, json.dumps(result))
        
        return result
    except Exception as e:
        logger.error(f"Error fetching movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/movies/{movie_id}", response_class=JSONResponse)
@rate_limit(max_requests=200, window_seconds=60)
async def get_movie_details(
    movie_id: int,
    db: Session = Depends(get_db)
):
    """Get detailed movie information"""
    try:
        # Try cache first
        cache_key = f"movie:{movie_id}"
        cached_result = redis_client.get(cache_key)
        if cached_result:
            return json.loads(cached_result)
        
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        
        # Get average rating from users
        avg_rating = db.query(func.avg(MovieRating.rating)).filter(
            MovieRating.movie_id == movie_id
        ).scalar() or 0.0
        
        # Get rating count
        rating_count = db.query(func.count(MovieRating.id)).filter(
            MovieRating.movie_id == movie_id
        ).scalar() or 0
        
        result = {
            "id": movie.id,
            "uuid": str(movie.uuid),
            "tmdb_id": movie.tmdb_id,
            "title": movie.title,
            "title_my": movie.title_my,
            "original_title": movie.original_title,
            "description": movie.description,
            "description_my": movie.description_my,
            "overview": movie.overview,
            "overview_my": movie.overview_my,
            "poster_path": movie.poster_path,
            "backdrop_path": movie.backdrop_path,
            "vote_average": movie.vote_average,
            "vote_count": movie.vote_count,
            "popularity": movie.popularity,
            "runtime": movie.runtime,
            "release_date": movie.release_date.isoformat() if movie.release_date else None,
            "genres": movie.genres,
            "cast": movie.cast,
            "director": movie.director,
            "production_company": movie.production_company,
            "budget": movie.budget,
            "revenue": movie.revenue,
            "quality": movie.quality,
            "language": movie.language,
            "subtitles": movie.subtitles,
            "status": movie.status,
            "file_size": movie.file_size,
            "user_rating": {
                "average": float(avg_rating),
                "count": rating_count
            },
            "created_at": movie.created_at.isoformat() if movie.created_at else None,
            "updated_at": movie.updated_at.isoformat() if movie.updated_at else None
        }
        
        # Cache for 10 minutes
        redis_client.setex(cache_key, 600, json.dumps(result))
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching movie details: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/api/movies/{movie_id}/rate")
async def rate_movie(
    movie_id: int,
    rating: float = Form(..., ge=1, le=10),
    review: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Rate a movie"""
    try:
        # Check if movie exists
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        
        # Check if user already rated this movie
        existing_rating = db.query(MovieRating).filter(
            and_(MovieRating.user_id == current_user.id, MovieRating.movie_id == movie_id)
        ).first()
        
        if existing_rating:
            # Update existing rating
            existing_rating.rating = rating
            existing_rating.review = review
            existing_rating.updated_at = datetime.utcnow()
        else:
            # Create new rating
            new_rating = MovieRating(
                user_id=current_user.id,
                movie_id=movie_id,
                rating=rating,
                review=review
            )
            db.add(new_rating)
        
        db.commit()
        
        # Clear cache
        redis_client.delete(f"movie:{movie_id}")
        
        return {"message": "Rating submitted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rating movie: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/api/movies/{movie_id}/watchlist")
async def add_to_watchlist(
    movie_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add movie to watchlist"""
    try:
        # Check if movie exists
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        
        # Check if already in watchlist
        existing = db.query(Watchlist).filter(
            and_(Watchlist.user_id == current_user.id, Watchlist.movie_id == movie_id)
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Movie already in watchlist")
        
        # Add to watchlist
        watchlist_item = Watchlist(
            user_id=current_user.id,
            movie_id=movie_id
        )
        db.add(watchlist_item)
        db.commit()
        
        return {"message": "Added to watchlist successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding to watchlist: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/search", response_class=JSONResponse)
@rate_limit(max_requests=50, window_seconds=60)
async def search_movies(
    q: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    filters: Optional[str] = Query(None),  # JSON string of filters
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Enhanced search with filters and history tracking"""
    try:
        # Parse filters
        filter_dict = {}
        if filters:
            try:
                filter_dict = json.loads(filters)
            except json.JSONDecodeError:
                pass
        
        # Build search query
        query = db.query(Movie)
        
        # Text search
        search_terms = q.lower().split()
        for term in search_terms:
            query = query.filter(
                or_(
                    func.lower(Movie.title).like(f"%{term}%"),
                    func.lower(Movie.title_my).like(f"%{term}%"),
                    func.lower(Movie.original_title).like(f"%{term}%"),
                    func.lower(Movie.description).like(f"%{term}%"),
                    func.lower(Movie.description_my).like(f"%{term}%")
                )
            )
        
        # Apply filters
        if filter_dict.get("genre"):
            query = query.filter(Movie.genres.contains([filter_dict["genre"]]))
        
        if filter_dict.get("year"):
            query = query.filter(
                func.extract('year', Movie.release_date) == filter_dict["year"]
            )
        
        if filter_dict.get("min_rating"):
            query = query.filter(Movie.vote_average >= filter_dict["min_rating"])
        
        if filter_dict.get("quality"):
            query = query.filter(Movie.quality == filter_dict["quality"])
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        skip = (page - 1) * limit
        movies = query.offset(skip).limit(limit).all()
        
        # Track search history if user is logged in
        if current_user:
            search_history = SearchHistory(
                user_id=current_user.id,
                query=q,
                results_count=total,
                filters=filter_dict
            )
            db.add(search_history)
            db.commit()
        
        result = {
            "query": q,
            "results": [
                {
                    "id": movie.id,
                    "uuid": str(movie.uuid),
                    "title": movie.title,
                    "title_my": movie.title_my,
                    "original_title": movie.original_title,
                    "description": movie.description,
                    "description_my": movie.description_my,
                    "poster_path": movie.poster_path,
                    "vote_average": movie.vote_average,
                    "popularity": movie.popularity,
                    "release_date": movie.release_date.isoformat() if movie.release_date else None,
                    "genres": movie.genres,
                    "quality": movie.quality,
                    "status": movie.status
                }
                for movie in movies
            ],
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": (total + limit - 1) // limit
            }
        }
        
        return result
    except Exception as e:
        logger.error(f"Error searching movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/recommendations")
async def get_recommendations(
    limit: int = Query(10, ge=1, le=50),
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get personalized movie recommendations"""
    try:
        if current_user:
            # Get user's rated movies
            user_ratings = db.query(MovieRating).filter(
                MovieRating.user_id == current_user.id
            ).all()
            
            if user_ratings:
                # Get genres from highly rated movies
                high_rated_movies = [r.movie_id for r in user_ratings if r.rating >= 7]
                if high_rated_movies:
                    # Find movies with similar genres
                    similar_movies = db.query(Movie).filter(
                        and_(
                            Movie.id.notin_(high_rated_movies),
                            Movie.genres.overlap(
                                db.query(Movie.genres).filter(Movie.id.in_(high_rated_movies))
                            )
                        )
                    ).order_by(desc(Movie.popularity)).limit(limit).all()
                    
                    return {
                        "type": "personalized",
                        "movies": [
                            {
                                "id": movie.id,
                                "title": movie.title,
                                "title_my": movie.title_my,
                                "poster_path": movie.poster_path,
                                "vote_average": movie.vote_average,
                                "popularity": movie.popularity
                            }
                            for movie in similar_movies
                        ]
                    }
        
        # Fallback to popular movies
        popular_movies = db.query(Movie).order_by(
            desc(Movie.popularity)
        ).limit(limit).all()
        
        return {
            "type": "popular",
            "movies": [
                {
                    "id": movie.id,
                    "title": movie.title,
                    "title_my": movie.title_my,
                    "poster_path": movie.poster_path,
                    "vote_average": movie.vote_average,
                    "popularity": movie.popularity
                }
                for movie in popular_movies
            ]
        }
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/stats")
async def get_system_stats(db: Session = Depends(get_db)):
    """Get system statistics"""
    try:
        total_movies = db.query(func.count(Movie.id)).scalar()
        total_users = db.query(func.count(User.id)).scalar()
        total_ratings = db.query(func.count(MovieRating.id)).scalar()
        avg_rating = db.query(func.avg(MovieRating.rating)).scalar() or 0.0
        
        # Recent activity
        recent_movies = db.query(func.count(Movie.id)).filter(
            Movie.created_at >= datetime.utcnow() - timedelta(days=7)
        ).scalar()
        
        recent_ratings = db.query(func.count(MovieRating.id)).filter(
            MovieRating.created_at >= datetime.utcnow() - timedelta(days=7)
        ).scalar()
        
        return {
            "total_movies": total_movies,
            "total_users": total_users,
            "total_ratings": total_ratings,
            "average_rating": float(avg_rating),
            "recent_activity": {
                "movies_added_7_days": recent_movies,
                "ratings_7_days": recent_ratings
            }
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error") 