from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional

from database import get_db
from models import User, Skill, StudentProfile, Job, Application
from security import verify_password, get_password_hash, create_access_token, decode_access_token
from ml_engine import calculate_match, get_skill_gap, get_recommendations

# ── Security scheme ──────────────────────────
security = HTTPBearer()

# ── Pydantic Schemas ──────────────────────────

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str  # STUDENT or RECRUITER

class LoginRequest(BaseModel):
    email: str
    password: str

class SkillsUpdateRequest(BaseModel):
    skills: List[str]
    bio: Optional[str] = None
    location: Optional[str] = None

class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[str] = None
    skills: Optional[List[str]] = None

class JobCreateRequest(BaseModel):
    title: str
    company: str
    location: Optional[str] = None
    salary_range: Optional[str] = None
    salaryRange: Optional[str] = None
    description: Optional[str] = None
    job_type: Optional[str] = None
    jobType: Optional[str] = None
    required_skills: Optional[List[str]] = None
    requiredSkills: Optional[List[str]] = None

class StatusUpdateRequest(BaseModel):
    status: str

# ── JWT Auth Dependency ───────────────────────
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    email = decode_access_token(token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def require_role(role: str):
    def check_role(current_user: User = Depends(get_current_user)):
        if current_user.role != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. {role} role required."
            )
        return current_user
    return check_role

# ══════════════════════════════════════════════
#   ROUTER 1: AUTH
# ══════════════════════════════════════════════
auth_router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@auth_router.post("/register")
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    email_clean = request.email.strip().lower()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    if request.role.upper() not in ["STUDENT", "RECRUITER"]:
        raise HTTPException(status_code=400, detail="Role must be STUDENT or RECRUITER")

    hashed_pw = get_password_hash(request.password)
    new_user = User(
        name=request.name.strip(),
        email=email_clean,
        password=hashed_pw,
        role=request.role.upper()
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if request.role == "STUDENT":
        profile = StudentProfile(user_id=new_user.id)
        db.add(profile)
        db.commit()

    token = create_access_token({"sub": new_user.email, "role": new_user.role})
    return {
        "token": token,
        "role": new_user.role,
        "name": new_user.name,
        "id": new_user.id
    }

@auth_router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email).first()

    if not user or not verify_password(request.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": user.email, "role": user.role})
    return {
        "token": token,
        "role": user.role,
        "name": user.name,
        "id": user.id
    }

# ══════════════════════════════════════════════
#   ROUTER 2: STUDENT
# ══════════════════════════════════════════════
student_router = APIRouter(prefix="/api/student", tags=["Student"])

@student_router.get("/profile")
def get_profile(current_user: User = Depends(require_role("STUDENT")),
                db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(
        StudentProfile.user_id == current_user.id
    ).first()

    skills = [s.name for s in profile.skills] if profile else []

    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "bio": profile.bio if profile else None,
        "location": profile.location if profile else None,
        "skills": skills
    }

@student_router.put("/profile")
def update_profile(request: ProfileUpdateRequest,
                   current_user: User = Depends(require_role("STUDENT")),
                   db: Session = Depends(get_db)):
    if request.name:
        current_user.name = request.name
        db.add(current_user)

    profile = db.query(StudentProfile).filter(
        StudentProfile.user_id == current_user.id
    ).first()

    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    if request.bio is not None:
        profile.bio = request.bio
    if request.location is not None:
        profile.location = request.location

    if request.skills is not None:
        new_skills = []
        for skill_name in request.skills:
            skill = db.query(Skill).filter(
                Skill.name.ilike(skill_name.strip())
            ).first()
            if not skill:
                skill = Skill(name=skill_name.strip().title())
                db.add(skill)
                db.flush()
            new_skills.append(skill)
        profile.skills = new_skills

    db.commit()
    return {"message": "Profile saved successfully"}

@student_router.get("/skills")
def get_skills(current_user: User = Depends(require_role("STUDENT")),
               db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(
        StudentProfile.user_id == current_user.id
    ).first()
    return [s.name for s in profile.skills] if profile else []

@student_router.put("/skills")
def update_skills(request: SkillsUpdateRequest,
                  current_user: User = Depends(require_role("STUDENT")),
                  db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(
        StudentProfile.user_id == current_user.id
    ).first()

    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    if request.bio is not None:
        profile.bio = request.bio
    if request.location is not None:
        profile.location = request.location

    new_skills = []
    for skill_name in request.skills:
        skill = db.query(Skill).filter(
            Skill.name.ilike(skill_name.strip())
        ).first()
        if not skill:
            skill = Skill(name=skill_name.strip().title())
            db.add(skill)
            db.flush()
        new_skills.append(skill)

    profile.skills = new_skills
    db.commit()
    return {"message": "Skills updated successfully", "skills": request.skills}

@student_router.get("/jobs/recommended")
def get_recommended_jobs(current_user: User = Depends(require_role("STUDENT")),
                         db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(
        StudentProfile.user_id == current_user.id
    ).first()

    student_skills = [s.name for s in profile.skills] if profile else []
    active_jobs = db.query(Job).filter(Job.status == "ACTIVE").all()

    recommendations = get_recommendations(student_skills, active_jobs)

    result = []
    for rec in recommendations:
        job = rec["job"]
        result.append({
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "salary_range": job.salary_range,
            "salaryRange": job.salary_range,
            "job_type": job.job_type,
            "jobType": job.job_type,
            "description": job.description,
            "required_skills": [s.name for s in job.required_skills],
            "requiredSkills": [s.name for s in job.required_skills],
            "match_percentage": rec["match_percentage"],
            "matchPercentage": rec["match_percentage"],
            "matched_skills": rec["matched_skills"],
            "matchedSkills": rec["matched_skills"],
            "missing_skills": rec["missing_skills"],
            "missingSkills": rec["missing_skills"],
            "created_at": str(job.created_at)
        })

    return result

@student_router.post("/jobs/{job_id}/apply")
def apply_to_job(job_id: int,
                 current_user: User = Depends(require_role("STUDENT")),
                 db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    existing = db.query(Application).filter(
        Application.student_id == current_user.id,
        Application.job_id == job_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already applied to this job")

    profile = db.query(StudentProfile).filter(
        StudentProfile.user_id == current_user.id
    ).first()
    student_skills = [s.name for s in profile.skills] if profile else []
    job_skills = [s.name for s in job.required_skills]
    match_pct = calculate_match(student_skills, job_skills)

    application = Application(
        student_id=current_user.id,
        job_id=job_id,
        match_percentage=match_pct,
        status="PENDING"
    )
    db.add(application)
    db.commit()
    return {"message": "Applied successfully!", "match_percentage": match_pct}

@student_router.get("/applications")
def get_my_applications(current_user: User = Depends(require_role("STUDENT")),
                        db: Session = Depends(get_db)):
    apps = db.query(Application).filter(
        Application.student_id == current_user.id
    ).order_by(Application.applied_at.desc()).all()

    result = []
    for app in apps:
        profile = db.query(StudentProfile).filter(
            StudentProfile.user_id == current_user.id
        ).first()
        student_skills = [s.name for s in profile.skills] if profile else []
        job_skills = [s.name for s in app.job.required_skills]
        gap = get_skill_gap(student_skills, job_skills)

        result.append({
            "id": app.id,
            "job_id": app.job.id,
            "job_title": app.job.title,
            "jobTitle": app.job.title,
            "company": app.job.company,
            "status": app.status,
            "match_percentage": app.match_percentage,
            "matchPercentage": app.match_percentage,
            "matched_skills": gap["matched_skills"],
            "matchedSkills": gap["matched_skills"],
            "missing_skills": gap["missing_skills"],
            "missingSkills": gap["missing_skills"],
            "applied_at": str(app.applied_at)
        })
    return result

# ══════════════════════════════════════════════
#   ROUTER 3: RECRUITER
# ══════════════════════════════════════════════
recruiter_router = APIRouter(prefix="/api/recruiter", tags=["Recruiter"])

@recruiter_router.post("/jobs")
def post_job(request: JobCreateRequest,
             current_user: User = Depends(require_role("RECRUITER")),
             db: Session = Depends(get_db)):
    
    skills_input = request.required_skills or request.requiredSkills or []
    salary_input = request.salary_range or request.salaryRange or ""
    job_type_input = request.job_type or request.jobType or "FULL_TIME"

    skills = []
    for skill_name in skills_input:
        skill = db.query(Skill).filter(Skill.name.ilike(skill_name.strip())).first()
        if not skill:
            skill = Skill(name=skill_name.strip().title())
            db.add(skill)
            db.flush()
        skills.append(skill)

    new_job = Job(
        title=request.title,
        company=request.company,
        location=request.location or "",
        salary_range=salary_input,
        description=request.description or "",
        job_type=job_type_input,
        recruiter_id=current_user.id,
        status="ACTIVE"
    )
    new_job.required_skills = skills
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return {"message": "Job posted successfully!", "job_id": new_job.id}

@recruiter_router.get("/jobs")
def get_my_jobs(current_user: User = Depends(require_role("RECRUITER")),
                db: Session = Depends(get_db)):
    jobs = db.query(Job).filter(Job.recruiter_id == current_user.id).all()

    result = []
    for job in jobs:
        applicant_count = db.query(Application).filter(
            Application.job_id == job.id
        ).count()

        top_match = db.query(Application).filter(
            Application.job_id == job.id
        ).order_by(Application.match_percentage.desc()).first()

        result.append({
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "status": job.status,
            "job_type": job.job_type,
            "jobType": job.job_type,
            "salary_range": job.salary_range,
            "salaryRange": job.salary_range,
            "required_skills": [s.name for s in job.required_skills],
            "requiredSkills": [s.name for s in job.required_skills],
            "applicant_count": applicant_count,
            "applicantCount": applicant_count,
            "top_match_percentage": top_match.match_percentage if top_match else 0,
            "topMatchPercentage": top_match.match_percentage if top_match else 0,
            "created_at": str(job.created_at)
        })
    return result

@recruiter_router.put("/jobs/{job_id}")
def update_job(job_id: int, request: StatusUpdateRequest,
               current_user: User = Depends(require_role("RECRUITER")),
               db: Session = Depends(get_db)):
    job = db.query(Job).filter(
        Job.id == job_id, Job.recruiter_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = request.status
    db.commit()
    return {"message": "Job updated successfully"}

@recruiter_router.delete("/jobs/{job_id}")
def delete_job(job_id: int,
               current_user: User = Depends(require_role("RECRUITER")),
               db: Session = Depends(get_db)):
    job = db.query(Job).filter(
        Job.id == job_id, Job.recruiter_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
    return {"message": "Job deleted successfully"}

@recruiter_router.get("/jobs/{job_id}/applicants")
def get_applicants(job_id: int,
                   current_user: User = Depends(require_role("RECRUITER")),
                   db: Session = Depends(get_db)):
    job = db.query(Job).filter(
        Job.id == job_id, Job.recruiter_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    apps = db.query(Application).filter(
        Application.job_id == job_id
    ).order_by(Application.match_percentage.desc()).all()

    result = []
    for app in apps:
        profile = db.query(StudentProfile).filter(
            StudentProfile.user_id == app.student_id
        ).first()
        student_skills = [s.name for s in profile.skills] if profile else []
        job_skills = [s.name for s in job.required_skills]
        gap = get_skill_gap(student_skills, job_skills)

        result.append({
            "application_id": app.id,
            "applicationId": app.id,
            "name": app.student.name,
            "email": app.student.email,
            "match_percentage": app.match_percentage,
            "matchPercentage": app.match_percentage,
            "status": app.status,
            "matched_skills": gap["matched_skills"],
            "matchedSkills": gap["matched_skills"],
            "missing_skills": gap["missing_skills"],
            "missingSkills": gap["missing_skills"],
            "applied_at": str(app.applied_at)
        })
    return result

@recruiter_router.put("/applications/{app_id}/status")
def update_application_status(app_id: int, request: StatusUpdateRequest,
                               current_user: User = Depends(require_role("RECRUITER")),
                               db: Session = Depends(get_db)):
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    app.status = request.status
    db.commit()
    return {"message": "Application status updated"}

# ══════════════════════════════════════════════
#   ROUTER 4: ADMIN
# ══════════════════════════════════════════════
admin_router = APIRouter(prefix="/api/admin", tags=["Admin"])

@admin_router.get("/users")
def get_all_users(current_user: User = Depends(require_role("ADMIN")),
                  db: Session = Depends(get_db)):
    users = db.query(User).all()
    result = []
    for user in users:
        profile = db.query(StudentProfile).filter(
            StudentProfile.user_id == user.id
        ).first()
        skills = [s.name for s in profile.skills] if profile else []

        result.append({
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "skills": skills,
            "created_at": str(user.created_at)
        })
    return result

@admin_router.delete("/users/{user_id}")
def delete_user(user_id: int,
                current_user: User = Depends(require_role("ADMIN")),
                db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return {"message": "User deleted successfully"}

@admin_router.get("/jobs")
def get_all_jobs(current_user: User = Depends(require_role("ADMIN")),
                 db: Session = Depends(get_db)):
    jobs = db.query(Job).all()
    result = []
    for job in jobs:
        applicant_count = db.query(Application).filter(
            Application.job_id == job.id
        ).count()
        result.append({
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "status": job.status,
            "required_skills": [s.name for s in job.required_skills],
            "requiredSkills": [s.name for s in job.required_skills],
            "applicant_count": applicant_count,
            "applicantCount": applicant_count,
            "created_at": str(job.created_at)
        })
    return result

@admin_router.delete("/jobs/{job_id}")
def admin_delete_job(job_id: int,
                     current_user: User = Depends(require_role("ADMIN")),
                     db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
    return {"message": "Job deleted successfully"}