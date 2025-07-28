<<<<<<< HEAD
# Telegram Movie Bot

A Telegram bot that can upload movies from torrents/magnet links to a channel and search for movies by title.

## Features

- Search for movies using torrent search APIs
- Download torrents/magnet links and upload them to a Telegram channel
- Search movies in the channel by title
- Interactive interface with inline buttons
- Web administration panel for managing movies
- User authentication and access control
- Persistent database storage using SQLite
- Sophisticated search capabilities

## Prerequisites

1. Python 3.9 or higher, or Docker
2. A Telegram bot token (get from [@BotFather](https://t.me/BotFather))
3. A Telegram channel where you're an admin

## Installation

### Option 1: Direct Installation

1. Clone this repository or download the source code
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Install aria2:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install aria2
   
   # macOS
   brew install aria2
   
   # Windows
   # Download from https://github.com/aria2/aria2/releases
   ```
5. Create a `.env` file based on `.env.example` and fill in your credentials:
   ```bash
   cp .env.example .env
   # Edit .env with your bot token and channel ID
   ```

### Option 2: Using Docker

1. Clone this repository or download the source code
2. Create a `.env` file based on `.env.example` and fill in your credentials:
   ```bash
   cp .env.example .env
   # Edit .env with your bot token and channel ID
   ```
3. Build the Docker image:
   ```bash
   docker-compose build
   ```
4. Run the container:
   ```bash
   docker-compose up
   ```

## Usage

1. Start all services:
   ```bash
   ./start-all.sh
   ```
2. In Telegram, find your bot and start a conversation
3. Use the following commands:
   - `/start` - Start the bot
   - `/search <title>` - Search for movies by title
   - Send a video file directly to the bot to upload it
   - Send a magnet link or HTTP link to download and upload

4. Access the web administration panel at `http://localhost:8080`
   - Default admin user: admin / admin (change in production!)

## How It Works

1. When you send a magnet link or HTTP link, the bot uses aria2 to download the file
2. After downloading, you can provide title and description for the movie
3. The bot uploads the movie to your Telegram channel
4. The bot keeps track of uploaded movies in a SQLite database
5. Users can search for movies in the channel using the bot or the web interface
6. Admin users can manage movies through the web administration panel

## Web Administration Panel

The bot includes a web administration panel with the following features:

- User authentication with login/logout
- Dashboard with all movies
- Movie management (edit, delete)
- Search functionality

## Database Persistence

All data is stored in a SQLite database (`movies.db`) which persists between restarts:

- Movies with metadata (title, description, etc.)
- User accounts with encrypted passwords

## Security

- Simple session management for the web interface
- Role-based access control for administration features

## Notes

- Large file uploads to Telegram have size limitations (20GB for bots as of 2023)
- Downloading and sharing copyrighted content may violate laws in your jurisdiction
- Make sure you comply with all applicable laws and regulations
- This bot is for educational purposes only

## Dependencies

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) - Modern Telegram Bot Framework for Python
- [FastAPI](https://fastapi.tiangolo.com/) - Web application framework for Python
- [SQLAlchemy](https://www.sqlalchemy.org/) - Database toolkit for Python
- [aria2](https://github.com/aria2/aria2) - Lightweight multi-protocol & multi-source command-line download utility
- [python-dotenv](https://github.com/theskumar/python-dotenv) - Loads environment variables from .env file
=======
# telegram-movie-bot
Telegram bot for upload movie to channel and bot web control panel.
>>>>>>> 0dedadd7f6f2d9d460197247611734729f9a187b
