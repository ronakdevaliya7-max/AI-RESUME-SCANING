"""
services/matcher.py — TF-IDF similarity and multi-factor scoring engine
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from services.nlp import clean_text
import re


def compute_tfidf_similarity(resume_text: str, job_text: str) -> float:
    """
    Compute cosine similarity between cleaned resume and job description
    using TF-IDF vectorization. Returns a float in [0, 1].
    """
    if not resume_text or not job_text:
        return 0.0
    cleaned_resume = clean_text(resume_text)
    cleaned_job = clean_text(job_text)
    if not cleaned_resume.strip() or not cleaned_job.strip():
        return 0.0
    try:
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform([cleaned_resume, cleaned_job])
        score = cosine_similarity(matrix[0], matrix[1])[0][0]
        return float(score)
    except Exception:
        return 0.0


def normalize_skill(s: str) -> str:
    s = s.lower().strip()
    s = s.replace("analisys", "analysis")
    s = re.sub(r'[^a-z0-9]', '', s)
    synonyms = {
        "aiml": "aiml",
        "ai": "aiml",
        "ml": "aiml",
        "artificialintelligence": "aiml",
        "artificialintelligencemachinelearning": "aiml",
        "machinelearning": "aiml",
        "deeplearning": "deeplearning",
        "dataanalisys": "dataanalysis",
        "dataanalysis": "dataanalysis",
        "dataanalytics": "dataanalysis",
        "datascience": "datascience",
        "js": "javascript",
        "reactjs": "react",
        "reactjavascript": "react",
        "nodejs": "nodejs",
        "node": "nodejs",
        "expressjs": "expressjs",
        "postgres": "postgresql",
        "postgresql": "postgresql",
        "dbms": "database",
        "database": "database",
        "restapi": "restapi",
        "restfulapi": "restapi",
        "oops": "oop",
        "objectorientedprogramming": "oop",
        "datastructures": "dsa",
        "cplus": "cplusplus",
        "cplusplus": "cplusplus",
        "cpp": "cplusplus",
        "csharp": "csharp",
        "dotnet": "dotnet",
        "net": "dotnet",
        "powerbi": "powerbi",
        "scikitlearn": "scikitlearn",
        "sklearn": "scikitlearn",
    }
    return synonyms.get(s, s)


def skill_match_score(candidate_skills: list, required_skills: list) -> float:
    """
    Percentage of required skills found in candidate skills.
    Returns a float in [0, 1].
    """
    if not required_skills:
        return 0.0
    candidate_norm = {normalize_skill(s) for s in candidate_skills}
    required_norm = [normalize_skill(s) for s in required_skills]
    matched = [r for r, r_norm in zip(required_skills, required_norm) if r_norm in candidate_norm]
    return len(matched) / len(required_skills)


def get_matched_and_missing(candidate_skills: list, required_skills: list):
    """Return two lists: matched skills and missing skills."""
    candidate_norm = {normalize_skill(s) for s in candidate_skills}
    matched = []
    missing = []
    for skill in required_skills:
        if normalize_skill(skill) in candidate_norm:
            matched.append(skill)
        else:
            missing.append(skill)
    return matched, missing


def experience_score(candidate_exp: str, required_exp: str) -> float:
    """
    Compare candidate experience vs required experience.
    Extracts numeric years and returns a 0–1 score.
    """
    def _parse_years(text: str) -> float:
        if not text:
            return 0.0
        match = re.search(r"(\d+\.?\d*)", str(text))
        return float(match.group(1)) if match else 0.0

    cand_yrs = _parse_years(candidate_exp)
    req_yrs = _parse_years(required_exp)

    if req_yrs == 0:
        return 1.0 if cand_yrs >= 0 else 0.0
    if cand_yrs >= req_yrs:
        return 1.0
    return cand_yrs / req_yrs


def education_score(candidate_edu: str, required_edu: str) -> float:
    """
    Keyword-based education match.
    Returns 1.0 if any required education keyword is found in candidate education.
    """
    if not required_edu or not candidate_edu:
        return 0.5  # neutral if no data
    edu_hierarchy = {
        "phd": 5, "doctorate": 5,
        "master": 4, "m.tech": 4, "m.sc": 4, "mba": 4, "mca": 4,
        "bachelor": 3, "b.tech": 3, "b.e": 3, "b.sc": 3, "bca": 3, "engineering": 3,
        "diploma": 2, "graduate": 2,
        "10+2": 1, "high school": 1,
    }
    cand_lower = candidate_edu.lower()
    req_lower = required_edu.lower()

    cand_level = max(
        (v for k, v in edu_hierarchy.items() if k in cand_lower), default=0
    )
    req_level = max(
        (v for k, v in edu_hierarchy.items() if k in req_lower), default=0
    )

    if req_level == 0:
        return 0.7  # no specific requirement
    if cand_level >= req_level:
        return 1.0
    return max(0.0, cand_level / req_level)


def final_score(skill: float, similarity: float, exp: float, edu: float) -> float:
    """
    Weighted scoring formula:
      - Skill Match:      40%
      - Text Similarity:  30%
      - Experience:       20%
      - Education:        10%
    Returns a float in [0, 100].
    """
    weighted = (skill * 0.40) + (similarity * 0.30) + (exp * 0.20) + (edu * 0.10)
    return round(weighted * 100, 2)


def determine_status(score: float) -> str:
    """Map numeric score to candidate status."""
    if score >= 75:
        return "Shortlisted"
    elif score >= 50:
        return "Consider"
    else:
        return "Reject"


def rank_candidates(candidates: list) -> list:
    """
    Sort candidates by match_score descending, assign rank 1, 2, 3...
    Expects list of dicts with 'match_score' key.
    """
    sorted_cands = sorted(candidates, key=lambda c: c.get("match_score", 0), reverse=True)
    for idx, cand in enumerate(sorted_cands):
        cand["rank"] = idx + 1
    return sorted_cands
