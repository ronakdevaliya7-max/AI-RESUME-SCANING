"""
routers/match.py — Candidate matching and ranking engine routes
"""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Candidate, Job
from schemas import CandidateResponse
from services.matcher import (
    compute_tfidf_similarity,
    skill_match_score,
    experience_score,
    education_score,
    final_score,
    determine_status,
    rank_candidates,
    get_matched_and_missing,
)

router = APIRouter()


@router.post("/{job_id}")
async def run_matching(job_id: UUID, db: Session = Depends(get_db)):
    """
    Run the full matching engine for all candidates uploaded for a given job.
    Updates each candidate's: match_score, matched_skills, missing_skills, status, rank.
    Returns the ranked list of candidates.
    """
    # Fetch the job
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    # Fetch all candidates linked to this job
    candidates = db.query(Candidate).filter(Candidate.job_id == job_id).all()
    if not candidates:
        return {
            "success": True,
            "data": [],
            "message": "No candidates uploaded for this job yet.",
        }

    job_text = f"{job.role_name} {job.description} {' '.join(job.required_skills or [])}"
    scored = []

    for candidate in candidates:
        resume_text = f"{candidate.name or ''} {' '.join(candidate.skills or [])} {candidate.education or ''} {candidate.experience or ''}"

        # Compute individual score components
        sim = compute_tfidf_similarity(resume_text, job_text)
        skill = skill_match_score(candidate.skills or [], job.required_skills or [])
        exp = experience_score(candidate.experience, job.experience_required)
        edu = education_score(candidate.education, job.qualification)

        score = final_score(skill, sim, exp, edu)
        matched, missing = get_matched_and_missing(candidate.skills or [], job.required_skills or [])
        status = determine_status(score)

        scored.append({
            "id": candidate.id,
            "match_score": score,
            "matched_skills": matched,
            "missing_skills": missing,
            "status": status,
        })

    # Rank all candidates by score descending
    ranked = rank_candidates(scored)

    # Update DB records
    for item in ranked:
        candidate = db.query(Candidate).filter(Candidate.id == item["id"]).first()
        if candidate:
            candidate.match_score = item["match_score"]
            candidate.matched_skills = item["matched_skills"]
            candidate.missing_skills = item["missing_skills"]
            candidate.status = item["status"]
            candidate.rank = item["rank"]

    db.commit()

    # Re-fetch for response
    updated_candidates = (
        db.query(Candidate)
        .filter(Candidate.job_id == job_id)
        .order_by(Candidate.rank.asc())
        .all()
    )
    return {
        "success": True,
        "data": [CandidateResponse.model_validate(c).model_dump(mode="json") for c in updated_candidates],
        "message": f"Matching complete. {len(updated_candidates)} candidate(s) ranked.",
    }
