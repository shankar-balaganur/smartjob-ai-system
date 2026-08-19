import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ── Cloud-Resilient Database Configuration ──
# Reads environment variable if set, otherwise tries local MySQL, then falls back to SQLite
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    # Try MySQL first (local development)
    mysql_url = "mysql+pymysql://root:Shankar%402004@localhost:3306/smartjob_db"
    try:
        test_engine = create_engine(mysql_url, connect_args={"connect_timeout": 2})
        with test_engine.connect():
            DATABASE_URL = mysql_url
            print("🗄️ Connected to local MySQL database!")
    except Exception:
        # Fallback to SQLite on Cloud/Render
        DATABASE_URL = "sqlite:///./smartjob.db"
        print("🗄️ Using local/cloud SQLite database: smartjob.db")

# Handle PostgreSQL URLs on Render if applicable
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Create Engine
connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()