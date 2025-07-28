# Telegram Movie Bot

A comprehensive Telegram bot for movie management with a modern web interface. This project combines a Telegram bot for movie uploads and a web application for browsing and managing movies.

## 🌟 Features

### Telegram Bot Features
- **Movie Upload**: Upload movies via Telegram bot
- **Torrent Support**: Download and process torrent files
- **Aria2c Integration**: Advanced download management
- **Channel Sharing**: Automatically share movies to Telegram channels
- **Multi-language Support**: Burmese and English language support

### Web Interface Features
- **Modern UI**: React/Next.js with Tailwind CSS
- **Movie Browsing**: Browse and search movies
- **Responsive Design**: Mobile-friendly interface
- **Real-time Search**: Instant movie search functionality
- **TMDB Integration**: Movie information from The Movie Database
- **Admin Panel**: Movie management interface

### Technical Features
- **FastAPI Backend**: High-performance API
- **SQLAlchemy ORM**: Database management
- **Docker Support**: Easy deployment with Docker
- **Multi-service Architecture**: PostgreSQL, Redis, Aria2c
- **TypeScript**: Type-safe frontend development

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- Docker (optional)
- Aria2c

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/sithu015/telegram-movie-bot.git
cd telegram-movie-bot
```

2. **Set up Python environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **Set up frontend**
```bash
cd frontend
npm install
```

4. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Initialize database**
```bash
python init_db.py
python add_sample_data.py
```

### Running the Application

#### Development Mode

1. **Start the backend**
```bash
source venv/bin/activate
python -m web.app
```

2. **Start the frontend**
```bash
cd frontend
npm run dev
```

3. **Start the Telegram bot**
```bash
source venv/bin/activate
python -m bot.bot
```

#### Docker Mode

```bash
docker-compose up -d
```

## 📁 Project Structure

```
telegram-movie-bot/
├── bot/                    # Telegram bot implementation
│   ├── bot.py             # Main bot entry point
│   ├── handlers.py        # Message handlers
│   └── downloader.py      # Download management
├── web/                   # Backend web application
│   ├── app.py            # FastAPI application
│   ├── models.py         # Database models
│   ├── templates/        # HTML templates
│   └── utils/            # Utility functions
├── frontend/             # React/Next.js frontend
│   ├── app/              # Next.js app directory
│   ├── components/       # React components
│   ├── lib/              # API utilities
│   └── types/            # TypeScript types
├── downloads/            # Downloaded files
├── config.py             # Configuration
├── requirements.txt      # Python dependencies
└── docker-compose.yml    # Docker configuration
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Bot Configuration
BOT_TOKEN=your_telegram_bot_token
CHANNEL_ID=your_channel_id

# Database
DATABASE_URL=sqlite:///./movies.db

# Aria2c
ARIA2C_RPC_URL=http://localhost:6800/rpc
ARIA2C_RPC_SECRET=movie_bot_secret_key_2025

# Web Application
WEB_APP_HOST=0.0.0.0
WEB_APP_PORT=8080
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin

# Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# TMDB API (optional)
TMDB_API_KEY=your_tmdb_api_key

# Redis
REDIS_URL=redis://localhost:6379

# Frontend
FRONTEND_URL=http://localhost:3000
```

## 🎯 Usage

### Telegram Bot

1. **Start the bot**
```bash
python -m bot.bot
```

2. **Upload movies**
   - Send video files directly to the bot
   - Send `.torrent` files for download
   - Bot will ask for movie title and description
   - Movies are automatically shared to the configured channel

### Web Interface

1. **Access the web interface**
   - Open `http://localhost:3000` in your browser
   - Browse movies in the database
   - Search for specific movies
   - View movie details and ratings

2. **Admin panel**
   - Access `http://localhost:8080` for admin interface
   - Manage movies in the database
   - Edit movie information
   - Delete movies

## 🔌 API Endpoints

### Backend API (`http://localhost:8080`)

- `GET /api/health` - Health check
- `GET /api/movies` - List all movies
- `GET /api/movies/{id}` - Get specific movie
- `GET /api/search?q={query}` - Search movies
- `GET /api/tmdb/search` - Search TMDB
- `GET /api/tmdb/popular` - Get popular movies

### Frontend (`http://localhost:3000`)

- `/` - Home page with movie listing
- `/search` - Search interface
- `/login` - Admin login
- `/dashboard` - Admin dashboard

## 🐳 Docker Deployment

### Using Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Services

- **PostgreSQL**: Database
- **Redis**: Caching
- **Aria2c**: Download management
- **Backend**: FastAPI application
- **Frontend**: Next.js application

## 🛠️ Development

### Backend Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn web.app:app --reload --host 0.0.0.0 --port 8080
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Database Management

```bash
# Initialize database
python init_db.py

# Add sample data
python add_sample_data.py

# Database migrations (if using Alembic)
alembic upgrade head
```

## 📊 Features in Detail

### Movie Management
- **Upload**: Support for video files and torrent downloads
- **Metadata**: Automatic extraction of movie information
- **Search**: Full-text search with Burmese language support
- **Categories**: Organize movies by genre, year, rating
- **Ratings**: User ratings and reviews system

### Download System
- **Aria2c Integration**: Advanced download management
- **Progress Tracking**: Real-time download progress
- **Queue Management**: Multiple download support
- **Error Handling**: Robust error recovery

### Web Interface
- **Modern Design**: Clean, responsive interface
- **Search**: Instant search with filters
- **Movie Cards**: Rich movie information display
- **Admin Panel**: Full movie management
- **Mobile Support**: Optimized for mobile devices

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) - Telegram Bot API wrapper
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [Next.js](https://nextjs.org/) - React framework
- [Tailwind CSS](https://tailwindcss.com/) - Utility-first CSS framework
- [The Movie Database](https://www.themoviedb.org/) - Movie information API

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Contact the development team
- Check the documentation

---

**Made with ❤️ for the Myanmar movie community**
