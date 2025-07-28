import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", 0)) if os.getenv("CHANNEL_ID") and os.getenv("CHANNEL_ID") != "0" else 0

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./movies.db")

# Aria2c RPC configuration
ARIA2C_RPC_URL = os.getenv("ARIA2C_RPC_URL", "http://localhost:6800/rpc")
ARIA2C_RPC_SECRET = os.getenv("ARIA2C_RPC_SECRET", "movie_bot_secret_key_2025")

# Web application configuration
WEB_APP_HOST = os.getenv("WEB_APP_HOST", "0.0.0.0")
WEB_APP_PORT = int(os.getenv("WEB_APP_PORT", 8080))
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin")