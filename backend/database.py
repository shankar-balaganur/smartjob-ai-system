from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ⚠️ Replace 'yourpassword' with your actual MySQL root password!
# Format: mysql+pymysql://username:password@localhost:3306/database_name
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:Shankar%402004@localhost:3306/smartjob_db"

# Create the SQLAlchemy Engine
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Create a SessionLocal class. Each instance is a database session.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all our database models
Base = declarative_base()

# Dependency function to use in our FastAPI routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()