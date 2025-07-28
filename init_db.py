from web.models import engine, Base
import os

def init_db():
    """Initialize the database."""
    # Remove existing database file if it exists
    db_file = "movies.db"
    if os.path.exists(db_file):
        print(f"Removing existing database file: {db_file}")
        os.remove(db_file)
    
    # Create all tables
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database initialized successfully.")

if __name__ == "__main__":
    init_db()