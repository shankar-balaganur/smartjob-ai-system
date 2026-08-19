from sqlalchemy import Column, Integer, String, Text, ForeignKey, Table, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

# ── ASSOCIATION TABLES FOR MANY-TO-MANY ──

student_skills = Table(
    'student_skills',
    Base.metadata,
    Column('student_id', Integer, ForeignKey('student_profiles.id'), primary_key=True),
    Column('skill_id', Integer, ForeignKey('skills.id'), primary_key=True)
)

job_skills = Table(
    'job_skills',
    Base.metadata,
    Column('job_id', Integer, ForeignKey('jobs.id'), primary_key=True),
    Column('skill_id', Integer, ForeignKey('skills.id'), primary_key=True)
)

# ── DATABASE MODELS ──

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False) # STUDENT, RECRUITER, ADMIN
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    profile = relationship("StudentProfile", back_populates="user", uselist=False)
    posted_jobs = relationship("Job", back_populates="recruiter")
    applications = relationship("Application", back_populates="student")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    bio = Column(Text, nullable=True)
    location = Column(String(100), nullable=True)

    # Relationships
    user = relationship("User", back_populates="profile")
    skills = relationship("Skill", secondary=student_skills)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    company = Column(String(100), nullable=False)
    location = Column(String(100), nullable=True)
    salary_range = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    job_type = Column(String(20), default="FULL_TIME")
    status = Column(String(20), default="ACTIVE")
    recruiter_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    recruiter = relationship("User", back_populates="posted_jobs")
    required_skills = relationship("Skill", secondary=job_skills)
    applications = relationship("Application", back_populates="job")


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"))
    job_id = Column(Integer, ForeignKey("jobs.id"))
    match_percentage = Column(Integer, nullable=True)
    status = Column(String(20), default="PENDING") # PENDING, REVIEWED, ACCEPTED, REJECTED
    applied_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    student = relationship("User", back_populates="applications")
    job = relationship("Job", back_populates="applications")