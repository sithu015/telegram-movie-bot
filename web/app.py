from fastapi import FastAPI, Depends, HTTPException, status, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from web.models import SessionLocal, Movie, User, SearchHistory
from config import ADMIN_USERNAME, ADMIN_PASSWORD, WEB_APP_HOST, WEB_APP_PORT, FRONTEND_URL
import hashlib
import os
import logging
from datetime import datetime, timedelta
from typing import List, Optional
import httpx
from web.utils.tmdb import tmdb_client

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Movie Bot API",
    description="Telegram Movie Bot Web API",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory="web/templates")
app.mount("/static", StaticFiles(directory="web/static"), name="static")

# Simple session storage (in production, use a proper session management system)
sessions = {}

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password):
    """Hash a password for storing."""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_session(session_id):
    """Verify if a session is valid."""
    return session_id in sessions

# API Routes
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.get("/api/movies", response_class=JSONResponse)
async def get_movies(
    skip: int = 0, 
    limit: int = 100, 
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all movies with optional search"""
    try:
        query = db.query(Movie)
        
        if search:
            query = query.filter(Movie.title.ilike(f"%{search}%"))
        
        movies = query.offset(skip).limit(limit).all()
        
        return {
            "movies": [
                {
                    "id": movie.id,
                    "title": movie.title,
                    "title_my": movie.title_my,
                    "description": movie.description,
                    "description_my": movie.description_my,
                    "poster_path": movie.poster_path,
                    "vote_average": movie.vote_average,
                    "release_date": movie.release_date.isoformat() if movie.release_date else None,
                    "created_at": movie.created_at.isoformat() if movie.created_at else None
                }
                for movie in movies
            ],
            "total": len(movies)
        }
    except Exception as e:
        logger.error(f"Error fetching movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/movies/{movie_id}", response_class=JSONResponse)
async def get_movie(movie_id: int, db: Session = Depends(get_db)):
    """Get a specific movie by ID"""
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        
        return {
            "id": movie.id,
            "title": movie.title,
            "title_my": movie.title_my,
            "description": movie.description,
            "description_my": movie.description_my,
            "poster_path": movie.poster_path,
            "backdrop_path": movie.backdrop_path,
            "vote_average": movie.vote_average,
            "vote_count": movie.vote_count,
            "release_date": movie.release_date.isoformat() if movie.release_date else None,
            "created_at": movie.created_at.isoformat() if movie.created_at else None
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/search", response_class=JSONResponse)
async def search_movies(
    q: str,
    db: Session = Depends(get_db)
):
    """Search movies by title"""
    try:
        movies = Movie.search_by_title(db, q)
        
        # Log search history
        search_history = SearchHistory(
            query=q,
            results_count=len(movies)
        )
        db.add(search_history)
        db.commit()
        
        return {
            "query": q,
            "results": [
                {
                    "id": movie.id,
                    "title": movie.title,
                    "title_my": movie.title_my,
                    "description": movie.description,
                    "poster_path": movie.poster_path,
                    "vote_average": movie.vote_average
                }
                for movie in movies
            ],
            "total": len(movies)
        }
    except Exception as e:
        logger.error(f"Error searching movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# TMDB Integration Endpoints
@app.get("/api/tmdb/search", response_class=JSONResponse)
async def search_tmdb_movies(q: str, page: int = 1):
    """Search movies on TMDB"""
    try:
        result = await tmdb_client.search_movies(q, page)
        if result:
            return {
                "query": q,
                "page": page,
                "results": result.get("results", []),
                "total_pages": result.get("total_pages", 0),
                "total_results": result.get("total_results", 0)
            }
        else:
            return {"query": q, "results": [], "total_pages": 0, "total_results": 0}
    except Exception as e:
        logger.error(f"Error searching TMDB: {e}")
        raise HTTPException(status_code=500, detail="Error searching TMDB")

@app.get("/api/tmdb/popular", response_class=JSONResponse)
async def get_tmdb_popular_movies(page: int = 1):
    """Get popular movies from TMDB"""
    try:
        result = await tmdb_client.get_popular_movies(page)
        if result:
            return {
                "page": page,
                "results": result.get("results", []),
                "total_pages": result.get("total_pages", 0),
                "total_results": result.get("total_results", 0)
            }
        else:
            return {"page": page, "results": [], "total_pages": 0, "total_results": 0}
    except Exception as e:
        logger.error(f"Error fetching popular movies: {e}")
        raise HTTPException(status_code=500, detail="Error fetching popular movies")

@app.get("/api/tmdb/movie/{movie_id}", response_class=JSONResponse)
async def get_tmdb_movie_details(movie_id: int):
    """Get detailed movie information from TMDB"""
    try:
        result = await tmdb_client.get_movie_details(movie_id)
        if result:
            return result
        else:
            raise HTTPException(status_code=404, detail="Movie not found on TMDB")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching movie details: {e}")
        raise HTTPException(status_code=500, detail="Error fetching movie details")

# Web Routes (existing functionality)
@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, db: Session = Depends(get_db)):
    try:
        # Get all movies and log the count for debugging
        movies = db.query(Movie).all()
        logger.info(f"Found {len(movies)} movies in database")
        
        # Log each movie for debugging
        for movie in movies:
            logger.info(f"Movie ID: {movie.id}, Title: {movie.title}")
        
        return templates.TemplateResponse("index.html", {"request": request, "movies": movies})
    except Exception as e:
        logger.error(f"Error fetching movies: {e}")
        return templates.TemplateResponse("index.html", {"request": request, "movies": []})

@app.get("/debug", response_class=HTMLResponse)
def debug_info(request: Request, db: Session = Depends(get_db)):
    """Debug endpoint to check database content"""
    try:
        movies = db.query(Movie).all()
        movie_info = []
        for movie in movies:
            movie_info.append({
                'id': movie.id,
                'title': movie.title,
                'description': movie.description,
                'created_at': str(movie.created_at)
            })
        return JSONResponse(content={
            'total_movies': len(movies),
            'movies': movie_info
        })
    except Exception as e:
        return JSONResponse(content={'error': str(e)})

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    # Simple authentication (in production, use a proper authentication system)
    if username == ADMIN_USERNAME and hash_password(password) == hash_password(ADMIN_PASSWORD):
        # Generate a simple session ID
        session_id = hashlib.sha256(f"{username}{password}".encode()).hexdigest()
        sessions[session_id] = username
        response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        response.set_cookie(key="session_id", value=session_id)
        return response
    else:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})

@app.get("/logout")
def logout(request: Request):
    session_id = request.cookies.get("session_id")
    if session_id in sessions:
        del sessions[session_id]
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("session_id")
    return response

@app.get("/movie/{movie_id}/edit", response_class=HTMLResponse)
def edit_movie_form(request: Request, movie_id: int, db: Session = Depends(get_db)):
    session_id = request.cookies.get("session_id")
    if not verify_session(session_id):
        return RedirectResponse(url="/login")
        
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        return templates.TemplateResponse("edit_movie.html", {"request": request, "movie": movie})
    except Exception as e:
        logger.error(f"Error fetching movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/movie/{movie_id}/edit")
def edit_movie(request: Request, movie_id: int, title: str = Form(...), description: str = Form(...), db: Session = Depends(get_db)):
    session_id = request.cookies.get("session_id")
    if not verify_session(session_id):
        return RedirectResponse(url="/login")
        
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        movie.title = title
        movie.description = description
        db.commit()
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    except Exception as e:
        logger.error(f"Error updating movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/movie/{movie_id}/delete")
def delete_movie(request: Request, movie_id: int, db: Session = Depends(get_db)):
    session_id = request.cookies.get("session_id")
    if not verify_session(session_id):
        return RedirectResponse(url="/login")
        
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")
        db.delete(movie)
        db.commit()
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    except Exception as e:
        logger.error(f"Error deleting movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting web app on {WEB_APP_HOST}:{WEB_APP_PORT}")
    uvicorn.run(app, host=WEB_APP_HOST, port=WEB_APP_PORT)