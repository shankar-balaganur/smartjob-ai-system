from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import engine, Base, SessionLocal
from models import User
from security import get_password_hash
from routes import auth_router, student_router, recruiter_router, admin_router

app = FastAPI(
    title="Smart Job Recommendation System API",
    version="1.0.0"
)

# ── CORS Middleware ───────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Auto-Create Tables & Seed Default Admin ───
@app.on_event("startup")
def create_tables_and_seed_admin():
    try:
        print("✅ Creating database tables...")
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables ready!")

        # Check and seed default admin account
        db: Session = SessionLocal()
        try:
            admin = db.query(User).filter(User.email == "admin@smartjob.com").first()
            if not admin:
                admin_user = User(
                    name="System Administrator",
                    email="admin@smartjob.com",
                    password=get_password_hash("admin123"),
                    role="ADMIN"
                )
                db.add(admin_user)
                db.commit()
                print("🛡️ Default Admin created: admin@smartjob.com / admin123")
            else:
                print("🛡️ Admin account verified (admin@smartjob.com)")
        except Exception as e:
            print(f"⚠️ Error seeding admin: {e}")
        finally:
            db.close()
    except Exception as err:
        print(f"⚠️ Startup database warning: {err}")

# ── Register Routers ──────────────────────────
app.include_router(auth_router)
app.include_router(student_router)
app.include_router(recruiter_router)
app.include_router(admin_router)

@app.get("/")
def root():
    return {
        "message": "✅ Smart Job System API is live and running on cloud!",
        "status": "healthy",
        "docs": "/docs",
        "version": "1.0.0"
    }