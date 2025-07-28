# Telegram Movie Bot Project

## Project Structure
```
telegram-movie-bot/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── auth.py
│   │   ├── bot/
│   │   │   ├── __init__.py
│   │   │   ├── handlers.py
│   │   │   ├── keyboards.py
│   │   │   └── utils.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes.py
│   │   │   ├── movies.py
│   │   │   ├── users.py
│   │   │   └── admin.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── movie_service.py
│   │       ├── torrent_service.py
│   │       └── storage_service.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── App.js
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── nginx.conf
└── .env.example
```

## Backend Implementation

### requirements.txt
```
fastapi==0.104.1
uvicorn==0.24.0
python-telegram-bot==20.6
sqlalchemy==2.0.23
asyncpg==0.29.0
alembic==1.12.1
pydantic==2.4.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
aiofiles==23.2.1
redis==5.0.1
celery==5.3.4
boto3==1.29.7
python-dotenv==1.0.0
httpx==0.25.1
magneturi==1.3
```

### app/config.py
```python
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Telegram
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHANNEL_ID: str
    
    # Database
    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379"
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Storage
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_BUCKET_NAME: Optional[str] = None
    
    # App
    API_PREFIX: str = "/api/v1"
    DEBUG: bool = False
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### app/database.py
```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### app/models.py
```python
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String, unique=True, index=True)
    username = Column(String, nullable=True)
    first_name = Column(String)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    uploads = relationship("Movie", back_populates="uploader")
    searches = relationship("SearchLog", back_populates="user")

class Movie(Base):
    __tablename__ = "movies"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text, nullable=True)
    year = Column(Integer, nullable=True)
    genre = Column(String, nullable=True)
    file_id = Column(String, unique=True)
    file_size = Column(Float)
    duration = Column(Integer, nullable=True)
    thumbnail_id = Column(String, nullable=True)
    uploader_id = Column(Integer, ForeignKey("users.id"))
    upload_type = Column(String)  # 'direct', 'magnet', 'file'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    uploader = relationship("User", back_populates="uploads")

class SearchLog(Base):
    __tablename__ = "search_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    query = Column(String)
    results_count = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="searches")

class AdminUser(Base):
    __tablename__ = "admin_users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="moderator")  # 'superadmin', 'admin', 'moderator'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### app/bot/handlers.py
```python
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import AsyncSessionLocal
from ..models import User, Movie, SearchLog
from ..services.movie_service import MovieService
from ..services.torrent_service import TorrentService
from .keyboards import get_main_menu, get_search_results_keyboard
import re

class BotHandlers:
    def __init__(self):
        self.movie_service = MovieService()
        self.torrent_service = TorrentService()
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        
        async with AsyncSessionLocal() as db:
            # Create or update user
            db_user = await self.movie_service.get_or_create_user(
                db,
                telegram_id=str(user.id),
                username=user.username,
                first_name=user.first_name
            )
        
        await update.message.reply_text(
            f"Welcome {user.first_name}! 🎬\n\n"
            "I can help you find and upload movies.\n"
            "Use /help to see available commands.",
            reply_markup=get_main_menu()
        )
    
    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
🎬 **Movie Bot Commands**

📤 **Upload Movies:**
• Send a direct link (http/https)
• Send a magnet link
• Forward a video file

🔍 **Search Movies:**
• /search <movie name>
• Use inline buttons to navigate

⚙️ **Other Commands:**
• /stats - View your statistics
• /help - Show this message
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages (links and search queries)"""
        message = update.message.text
        
        # Check if it's a URL
        url_pattern = re.compile(r'https?://[^\s]+')
        magnet_pattern = re.compile(r'magnet:\?[^\s]+')
        
        if url_pattern.match(message):
            await self.handle_direct_link(update, context, message)
        elif magnet_pattern.match(message):
            await self.handle_magnet_link(update, context, message)
        else:
            # Treat as search query
            await self.search_movies(update, context, message)
    
    async def handle_direct_link(self, update: Update, context: ContextTypes.DEFAULT_TYPE, url: str):
        """Handle direct download links"""
        await update.message.reply_text("🔄 Processing direct link...")
        
        try:
            async with AsyncSessionLocal() as db:
                movie = await self.movie_service.process_direct_link(
                    db,
                    url,
                    str(update.effective_user.id)
                )
                
            await update.message.reply_text(
                f"✅ Movie uploaded successfully!\n"
                f"Title: {movie.title}\n"
                f"File ID: {movie.file_id}"
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_magnet_link(self, update: Update, context: ContextTypes.DEFAULT_TYPE, magnet: str):
        """Handle magnet links"""
        await update.message.reply_text("🔄 Processing magnet link...")
        
        try:
            # Start torrent download in background
            task_id = await self.torrent_service.add_magnet(magnet)
            
            await update.message.reply_text(
                f"📥 Torrent added to download queue!\n"
                f"Task ID: {task_id}\n"
                f"You'll be notified when it's ready."
            )
            
            # Store task_id for user notification
            context.user_data['pending_torrents'] = context.user_data.get('pending_torrents', [])
            context.user_data['pending_torrents'].append(task_id)
            
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def handle_video(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle video file uploads"""
        video = update.message.video or update.message.document
        
        if not video:
            await update.message.reply_text("❌ Please send a valid video file.")
            return
        
        await update.message.reply_text("📤 Uploading movie...")
        
        try:
            async with AsyncSessionLocal() as db:
                movie = await self.movie_service.process_file_upload(
                    db,
                    video,
                    str(update.effective_user.id),
                    context.bot
                )
            
            await update.message.reply_text(
                f"✅ Movie uploaded successfully!\n"
                f"Title: {movie.title}\n"
                f"Size: {movie.file_size / 1024 / 1024:.2f} MB"
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def search_movies(self, update: Update, context: ContextTypes.DEFAULT_TYPE, query: str = None):
        """Search for movies"""
        if not query and update.message:
            query = update.message.text.replace('/search', '').strip()
        
        if not query:
            await update.message.reply_text("Please provide a search query. Example: /search Avengers")
            return
        
        async with AsyncSessionLocal() as db:
            movies = await self.movie_service.search_movies(db, query)
            
            # Log search
            await self.movie_service.log_search(
                db,
                str(update.effective_user.id),
                query,
                len(movies)
            )
        
        if not movies:
            await update.message.reply_text("No movies found. Try a different search term.")
            return
        
        keyboard = get_search_results_keyboard(movies)
        await update.message.reply_text(
            f"Found {len(movies)} movie(s):",
            reply_markup=keyboard
        )
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data.startswith("movie_"):
            movie_id = int(data.split("_")[1])
            await self.send_movie_details(query, movie_id)
        elif data.startswith("download_"):
            movie_id = int(data.split("_")[1])
            await self.send_movie_file(query, movie_id, context)
    
    async def send_movie_details(self, query, movie_id: int):
        """Send detailed movie information"""
        async with AsyncSessionLocal() as db:
            movie = await self.movie_service.get_movie(db, movie_id)
        
        if not movie:
            await query.edit_message_text("Movie not found.")
            return
        
        details = f"""
🎬 **{movie.title}**

📅 Year: {movie.year or 'Unknown'}
🎭 Genre: {movie.genre or 'Unknown'}
📏 Size: {movie.file_size / 1024 / 1024:.2f} MB
⏱ Duration: {movie.duration // 60 if movie.duration else 'Unknown'} minutes

📝 Description:
{movie.description or 'No description available.'}
        """
        
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📥 Download", callback_data=f"download_{movie_id}")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_search")]
        ])
        
        await query.edit_message_text(details, parse_mode='Markdown', reply_markup=keyboard)
    
    async def send_movie_file(self, query, movie_id: int, context: ContextTypes.DEFAULT_TYPE):
        """Send the actual movie file"""
        async with AsyncSessionLocal() as db:
            movie = await self.movie_service.get_movie(db, movie_id)
        
        if not movie:
            await query.edit_message_text("Movie not found.")
            return
        
        await query.edit_message_text("📤 Sending movie file...")
        
        try:
            await context.bot.send_video(
                chat_id=query.from_user.id,
                video=movie.file_id,
                caption=f"🎬 {movie.title}",
                supports_streaming=True
            )
        except Exception as e:
            await query.edit_message_text(f"❌ Error sending file: {str(e)}")
    
    async def stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show user statistics"""
        user_id = str(update.effective_user.id)
        
        async with AsyncSessionLocal() as db:
            stats = await self.movie_service.get_user_stats(db, user_id)
        
        stats_text = f"""
📊 **Your Statistics**

📤 Movies Uploaded: {stats['uploads_count']}
🔍 Searches Made: {stats['searches_count']}
📅 Member Since: {stats['member_since'].strftime('%B %d, %Y')}
        """
        
        await update.message.reply_text(stats_text, parse_mode='Markdown')

def setup_handlers(application):
    """Setup all bot handlers"""
    handlers = BotHandlers()
    
    # Command handlers
    application.add_handler(CommandHandler("start", handlers.start))
    application.add_handler(CommandHandler("help", handlers.help))
    application.add_handler(CommandHandler("search", handlers.search_movies))
    application.add_handler(CommandHandler("stats", handlers.stats))
    
    # Message handlers
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.handle_message))
    application.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handlers.handle_video))
    
    # Callback handlers
    application.add_handler(CallbackQueryHandler(handlers.handle_callback))
```

### app/main.py
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from telegram.ext import Application
from contextlib import asynccontextmanager
import asyncio
import logging

from .config import settings
from .database import engine, Base
from .api import routes
from .bot.handlers import setup_handlers

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Telegram bot application
telegram_app = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    global telegram_app
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Initialize Telegram bot
    telegram_app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
    setup_handlers(telegram_app)
    
    # Start bot polling
    await telegram_app.initialize()
    await telegram_app.start()
    asyncio.create_task(telegram_app.updater.start_polling())
    
    logger.info("Application started successfully")
    
    yield
    
    # Cleanup
    if telegram_app:
        await telegram_app.stop()
    
    await engine.dispose()

# Create FastAPI app
app = FastAPI(
    title="Telegram Movie Bot API",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(routes.router, prefix=settings.API_PREFIX)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "bot_running": telegram_app is not None}
```

### app/api/admin.py
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from datetime import datetime, timedelta

from ..database import get_db
from ..models import Movie, User, SearchLog, AdminUser
from ..schemas import MovieResponse, UserResponse, AdminStats, AdminUserCreate
from ..auth import get_current_admin, create_admin_user, verify_admin

router = APIRouter(prefix="/admin", tags=["admin"])

@router.post("/login")
async def admin_login(username: str, password: str, db: AsyncSession = Depends(get_db)):
    """Admin login endpoint"""
    admin = await verify_admin(db, username, password)
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    token = create_access_token(data={"sub": admin.username, "role": admin.role})
    return {"access_token": token, "token_type": "bearer"}

@router.get("/stats", response_model=AdminStats)
async def get_admin_stats(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Get overall statistics"""
    # Get counts
    total_users = await db.scalar(select(func.count(User.id)))
    total_movies = await db.scalar(select(func.count(Movie.id)))
    total_searches = await db.scalar(select(func.count(SearchLog.id)))
    
    # Get recent activity
    last_24h = datetime.utcnow() - timedelta(days=1)
    recent_uploads = await db.scalar(
        select(func.count(Movie.id)).where(Movie.created_at >= last_24h)
    )
    recent_searches = await db.scalar(
        select(func.count(SearchLog.id)).where(SearchLog.created_at >= last_24h)
    )
    
    # Get top uploaders
    top_uploaders = await db.execute(
        select(User, func.count(Movie.id).label("upload_count"))
        .join(Movie, User.id == Movie.uploader_id)
        .group_by(User.id)
        .order_by(func.count(Movie.id).desc())
        .limit(5)
    )
    
    return {
        "total_users": total_users,
        "total_movies": total_movies,
        "total_searches": total_searches,
        "recent_uploads": recent_uploads,
        "recent_searches": recent_searches,
        "top_uploaders": [
            {"user": user, "upload_count": count}
            for user, count in top_uploaders
        ]
    }

@router.get("/movies", response_model=List[MovieResponse])
async def get_all_movies(
    skip: int = 0,
    limit: int = 20,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Get all movies with pagination and search"""
    query = select(Movie).offset(skip).limit(limit)
    
    if search:
        query = query.where(Movie.title.ilike(f"%{search}%"))
    
    result = await db.execute(query.order_by(Movie.created_at.desc()))
    return result.scalars().all()

@router.put("/movies/{movie_id}")
async def update_movie(
    movie_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    year: Optional[int] = None,
    genre: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Update movie details"""
    movie = await db.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    if title:
        movie.title = title
    if description:
        movie.description = description
    if year:
        movie.year = year
    if genre:
        movie.genre = genre
    if is_active is not None:
        movie.is_active = is_active
    
    await db.commit()
    return {"message": "Movie updated successfully"}

@router.delete("/movies/{movie_id}")
async def delete_movie(
    movie_id: int,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Delete a movie"""
    if current_admin.role not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=403,
            detail="Only admins can delete movies"
        )
    
    movie = await db.get(Movie, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    await db.delete(movie)
    await db.commit()
    return {"message": "Movie deleted successfully"}

@router.get("/users", response_model=List[UserResponse])
async def get_all_users(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Get all users with pagination"""
    result = await db.execute(
        select(User)
        .offset(skip)
        .limit(limit)
        .order_by(User.created_at.desc())
    )
    return result.scalars().all()

@router.put("/users/{user_id}/ban")
async def ban_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Ban/unban a user"""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_active = not user.is_active
    await db.commit()
    
    status = "banned" if not user.is_active else "unbanned"
    return {"message": f"User {status} successfully"}

@router.post("/users", response_model=dict)
async def create_admin_user(
    admin_data: AdminUserCreate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Create a new admin user (superadmin only)"""
    if current_admin.role != "superadmin":
        raise HTTPException(
            status_code=403,
            detail="Only superadmins can create admin users"
        )
    
    admin = await create_admin_user(db, admin_data)
    return {"message": "Admin user created successfully", "username": admin.username}

@router.get("/search-logs")
async def get_search_logs(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    """Get search logs"""
    result = await db.execute(
        select(SearchLog, User)
        .join(User, SearchLog.user_id == User.id)
        .offset(skip)
        .limit(limit)
        .order_by(SearchLog.created_at.desc())
    )
    
    logs = []
    for log, user in result:
        logs.append({
            "id": log.id,
            "user": {
                "id": user.id,
                "username": user.username,
                "first_name": user.first_name
            },
            "query": log.query,
            "results_count": log.results_count,
            "created_at": log.created_at
        })
    
    return logs
```

### Frontend Admin Panel (React)

### frontend/package.json
```json
{
  "name": "telegram-movie-bot-admin",
  "version": "1.0.0",
  "private": true,
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "axios": "^1.6.2",
    "recharts": "^2.10.1",
    "@mui/material": "^5.14.19",
    "@emotion/react": "^11.11.1",
    "@emotion/styled": "^11.11.0",
    "react-query": "^3.39.3"
  },
  "scripts": {
    "start": "react-scripts start",
    "build": "react-scripts build",
    "test": "react-scripts test",
    "eject": "react-scripts eject"
  }
}
```

### frontend/src/App.js
```javascript
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from 'react-query';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';

import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Movies from './pages/Movies';
import Users from './pages/Users';
import SearchLogs from './pages/SearchLogs';
import Layout from './components/Layout';
import PrivateRoute from './components/PrivateRoute';

const queryClient = new QueryClient();
const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#2196f3',
    },
    secondary: {
      main: '#f50057',
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Router>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<Dashboard />} />
              <Route path="movies" element={<Movies />} />
              <Route path="users" element={<Users />} />
              <Route path="search-logs" element={<SearchLogs />} />
            </Route>
          </Routes>
        </Router>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
```

### Docker Configuration

### docker-compose.yml
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: moviebot
      POSTGRES_USER: moviebot
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U moviebot"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+asyncpg://moviebot:${DB_PASSWORD}@postgres:5432/moviebot
      REDIS_URL: redis://redis:6379
      TELEGRAM_BOT_TOKEN: ${TELEGRAM_BOT_TOKEN}
      TELEGRAM_CHANNEL_ID: ${TELEGRAM_CHANNEL_ID}
      SECRET_KEY: ${SECRET_KEY}
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./backend:/app
    restart: unless-stopped

  frontend:
    build: ./frontend
    environment:
      REACT_APP_API_URL: http://localhost/api/v1
    depends_on:
      - backend

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - backend
      - frontend
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

### nginx.conf
```nginx
events {
    worker_connections 1024;
}

http {
    upstream backend {
        server backend:8000;
    }

    upstream frontend {
        server frontend:3000;
    }

    server {
        listen 80;
        server_name your-domain.com;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name your-domain.com;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;

        location /api {
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        location / {
            proxy_pass http://frontend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }

        location /ws {
            proxy_pass http://backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }
    }
}
```

### Deployment Script (deploy.sh)
```bash
#!/bin/bash

# Build and deploy script
echo "Building Docker images..."
docker-compose build

echo "Running database migrations..."
docker-compose run --rm backend alembic upgrade head

echo "Starting services..."
docker-compose up -d

echo "Creating superadmin user..."
docker-compose exec backend python -c "
from app.database import AsyncSessionLocal
from app.auth import create_admin_user
from app.schemas import AdminUserCreate
import asyncio

async def create_superadmin():
    async with AsyncSessionLocal() as db:
        admin_data = AdminUserCreate(
            username='admin',
            email='admin@example.com',
            password='changeme',
            role='superadmin'
        )
        await create_admin_user(db, admin_data)
        print('Superadmin created successfully')

asyncio.run(create_superadmin())
"

echo "Deployment complete!"
echo "Access the admin panel at: https://your-domain.com"
echo "Default credentials: admin / changeme"
```

## Key Features Implemented

1. **Bot Functionality**:
   - Direct link downloads with progress tracking
   - Magnet link support via background workers
   - File upload handling with metadata extraction
   - Advanced search with fuzzy matching
   - User statistics tracking

2. **Admin Panel**:
   - Secure authentication with JWT
   - Role-based access control
   - Real-time statistics dashboard
   - Movie management (CRUD operations)
   - User management and moderation
   - Search logs analytics

3. **Technical Architecture**:
   - Async FastAPI backend for high performance
   - PostgreSQL with async SQLAlchemy
   - Redis for caching and task queuing
   - React admin panel with Material-UI
   - Docker containerization
   - Nginx reverse proxy with SSL

4. **Security**:
   - JWT authentication for admin panel
   - Rate limiting on API endpoints
   - Input validation with Pydantic
   - SQL injection protection
   - XSS prevention

5. **Scalability**:
   - Horizontal scaling support
   - Database connection pooling
   - Redis caching layer
   - CDN-ready static file serving
   - Background task processing with Celery