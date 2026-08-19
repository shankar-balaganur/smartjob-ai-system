from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List

# ==========================================================
#   SMART JOB MATCHING ENGINE
#   Uses: TF-IDF + Cosine Similarity (scikit-learn)
# ==========================================================
# HOW IT WORKS:
# 1. Take student skills:   ["Java", "Spring Boot", "MySQL"]
# 2. Take job skills:       ["Java", "Docker", "MySQL", "Spring Boot"]
# 3. Convert to text:       "java spring boot mysql"
# 4. TF-IDF converts text to math vectors (arrays of numbers)
# 5. Cosine Similarity measures the angle between the two vectors
# 6. Result: 75% match (student has 3 out of 4 required skills)
# ==========================================================

def calculate_match(student_skills: List[str], job_skills: List[str]) -> int:
    """
    Calculates the match percentage between student skills and job required skills.
    Returns an integer from 0 to 100.
    """
    if not student_skills or not job_skills:
        return 0

    # Convert skill lists to lowercase strings for comparison
    student_text = " ".join([skill.lower() for skill in student_skills])
    job_text = " ".join([skill.lower() for skill in job_skills])

    # If the texts are identical, it's a 100% match
    if student_text == job_text:
        return 100

    # TF-IDF Vectorizer converts words into numerical vectors
    vectorizer = TfidfVectorizer()
    
    try:
        # Fit the vectorizer on both texts together
        tfidf_matrix = vectorizer.fit_transform([student_text, job_text])
        
        # Calculate cosine similarity between the two vectors
        # Result is between 0.0 (no match) and 1.0 (perfect match)
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
        
        # Convert to a percentage (0 to 100)
        match_percentage = int(similarity[0][0] * 100)
        return match_percentage
    except Exception:
        return 0


def get_skill_gap(student_skills: List[str], job_skills: List[str]) -> dict:
    """
    Returns which skills match and which are missing.
    This powers the Skill Gap Analysis feature on the frontend.
    
    Example return:
    {
        "matched_skills": ["Java", "MySQL"],
        "missing_skills": ["Docker", "Spring Boot"]
    }
    """
    student_lower = {skill.lower() for skill in student_skills}
    job_lower = {skill.lower(): skill for skill in job_skills}

    matched = []
    missing = []

    for skill_lower, skill_original in job_lower.items():
        if skill_lower in student_lower:
            matched.append(skill_original)
        else:
            missing.append(skill_original)

    return {
        "matched_skills": matched,
        "missing_skills": missing
    }


def get_recommendations(student_skills: List[str], all_jobs: list) -> list:
    """
    Given a student's skills, scores ALL active jobs by match percentage.
    Returns jobs sorted from highest match to lowest.
    This is the AI recommendation engine!
    """
    recommendations = []

    for job in all_jobs:
        job_skills = [skill.name for skill in job.required_skills]
        match_pct = calculate_match(student_skills, job_skills)
        gap = get_skill_gap(student_skills, job_skills)

        recommendations.append({
            "job": job,
            "match_percentage": match_pct,
            "matched_skills": gap["matched_skills"],
            "missing_skills": gap["missing_skills"]
        })

    # Sort by match percentage — highest first
    recommendations.sort(key=lambda x: x["match_percentage"], reverse=True)
    return recommendations