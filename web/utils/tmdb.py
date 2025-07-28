import httpx
import logging
from typing import List, Dict, Optional
from config import TMDB_API_KEY, TMDB_BASE_URL

logger = logging.getLogger(__name__)

class TMDBClient:
    def __init__(self):
        self.api_key = TMDB_API_KEY
        self.base_url = TMDB_BASE_URL
        self.client = httpx.AsyncClient(timeout=30.0)

    async def search_movies(self, query: str, page: int = 1) -> Optional[Dict]:
        """Search movies on TMDB"""
        if not self.api_key:
            logger.warning("TMDB API key not configured")
            return None

        try:
            url = f"{self.base_url}/search/movie"
            params = {
                "api_key": self.api_key,
                "query": query,
                "page": page,
                "language": "en-US"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error searching TMDB: {e}")
            return None

    async def get_popular_movies(self, page: int = 1) -> Optional[Dict]:
        """Get popular movies from TMDB"""
        if not self.api_key:
            logger.warning("TMDB API key not configured")
            return None

        try:
            url = f"{self.base_url}/movie/popular"
            params = {
                "api_key": self.api_key,
                "page": page,
                "language": "en-US"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching popular movies: {e}")
            return None

    async def get_movie_details(self, movie_id: int) -> Optional[Dict]:
        """Get detailed movie information"""
        if not self.api_key:
            logger.warning("TMDB API key not configured")
            return None

        try:
            url = f"{self.base_url}/movie/{movie_id}"
            params = {
                "api_key": self.api_key,
                "language": "en-US",
                "append_to_response": "credits,videos,images"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching movie details: {e}")
            return None

    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

# Global TMDB client instance
tmdb_client = TMDBClient() 