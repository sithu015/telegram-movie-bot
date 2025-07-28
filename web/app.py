from fastapi import FastAPI, Depends, HTTPException, status, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from web.models import SessionLocal, Movie
from config import ADMIN_USERNAME, ADMIN_PASSWORD, WEB_APP_HOST, WEB_APP_PORT
import hashlib
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()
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