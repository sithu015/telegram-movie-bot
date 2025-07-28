#!/usr/bin/env python3
"""
Script to add sample movie data to the database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from web.models import SessionLocal, Movie
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_sample_movies():
    """Add sample movies to the database"""
    db = SessionLocal()
    
    try:
        # Sample movies data
        sample_movies = [
            {
                "title": "The Shawshank Redemption",
                "title_my": "သူရဲကောင်း ရှော့ရှန့်",
                "description": "Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.",
                "description_my": "ထောင်ထဲမှာ နှစ်ယောက်တည်း နေထိုင်ရင်း မိတ်ဆွေဖြစ်လြပြီး နောက်ဆုံးမှာ လွတ်မြောက်သွားကြသည်။",
                "poster_path": "/q6y0Go1tsGEsmtFryDOJo3dEmqu.jpg",
                "backdrop_path": "/kXfqcdQKsToO0OUXHcrrNCHDBzO.jpg",
                "vote_average": 9.3,
                "vote_count": 25000,
                "release_date": datetime(1994, 9, 22),
                "file_size": 2147483648,  # 2GB
                "uploader_id": 123456789
            },
            {
                "title": "The Godfather",
                "title_my": "ဘုရားကြီး",
                "description": "The aging patriarch of an organized crime dynasty transfers control of his clandestine empire to his reluctant son.",
                "description_my": "အဖေကြီးက သူ့ရဲ့ မှောင်ခိုလုပ်ငန်းကို သားကို လွှဲအပ်လိုက်သည်။",
                "poster_path": "/3bhkrj58Vtu7enYsRolD1fZdja1.jpg",
                "backdrop_path": "/tmU7GeKVybMWFNowW9a6NGFfWmo.jpg",
                "vote_average": 9.2,
                "vote_count": 19000,
                "release_date": datetime(1972, 3, 14),
                "file_size": 3221225472,  # 3GB
                "uploader_id": 123456789
            },
            {
                "title": "The Dark Knight",
                "title_my": "အမှောင်သူရဲကောင်း",
                "description": "When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice.",
                "description_my": "ဂိုသမ်မြို့ကို ဂျိုကာက ဖျက်ဆီးနေတဲ့အခါ ဘက်မန်းက သူ့ရဲ့ စိတ်ဓာတ်နဲ့ ရုပ်ပိုင်းဆိုင်ရာ စမ်းသပ်မှုတွေကို ရင်ဆိုင်ရသည်။",
                "poster_path": "/qJ2tW6WMUDux911r6m7haRef0WH.jpg",
                "backdrop_path": "/hkBaDkMWbLaf8B1lsWsKX7Ew3Xq.jpg",
                "vote_average": 9.0,
                "vote_count": 30000,
                "release_date": datetime(2008, 7, 16),
                "file_size": 4294967296,  # 4GB
                "uploader_id": 123456789
            },
            {
                "title": "Pulp Fiction",
                "title_my": "ပါ့ဖ် ဖစ်ရှင်",
                "description": "The lives of two mob hitmen, a boxer, a gangster and his wife, and a pair of diner bandits intertwine in four tales of violence and redemption.",
                "description_my": "အကြမ်းဖက်မှုနဲ့ လွတ်မြောက်ခြင်း ဇာတ်လမ်း လေးခုမှာ လူတွေရဲ့ ဘဝတွေ ရောထားသည်။",
                "poster_path": "/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg",
                "backdrop_path": "/suaEOtk1N1sgg2QM528GluxMcO.jpg",
                "vote_average": 8.9,
                "vote_count": 21000,
                "release_date": datetime(1994, 9, 10),
                "file_size": 1610612736,  # 1.5GB
                "uploader_id": 123456789
            },
            {
                "title": "Fight Club",
                "title_my": "ခိုက်ရန်ဖြစ်ကလပ်",
                "description": "An insomniac office worker and a devil-may-care soapmaker form an underground fight club that evolves into something much, much more.",
                "description_my": "အိပ်မပျော်တဲ့ ရုံးဝန်ထမ်းနဲ့ ဆပ်ပြာလုပ်သူတို့က မြေအောက် ခိုက်ရန်ကလပ် ဖွဲ့ကြသည်။",
                "poster_path": "/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg",
                "backdrop_path": "/52AfXWuXCHn3UjD17rBruA9f5qb.jpg",
                "vote_average": 8.8,
                "vote_count": 26000,
                "release_date": datetime(1999, 10, 12),
                "file_size": 2684354560,  # 2.5GB
                "uploader_id": 123456789
            }
        ]
        
        # Add movies to database
        for movie_data in sample_movies:
            # Check if movie already exists
            existing_movie = db.query(Movie).filter(Movie.title == movie_data["title"]).first()
            if existing_movie:
                logger.info(f"Movie '{movie_data['title']}' already exists, skipping...")
                continue
                
            movie = Movie(**movie_data)
            db.add(movie)
            logger.info(f"Added movie: {movie_data['title']}")
        
        db.commit()
        logger.info("Sample movies added successfully!")
        
        # Print summary
        total_movies = db.query(Movie).count()
        logger.info(f"Total movies in database: {total_movies}")
        
    except Exception as e:
        logger.error(f"Error adding sample movies: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    add_sample_movies() 