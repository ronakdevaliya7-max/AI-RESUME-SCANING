"""
routers/resume.py — Resume upload, parse, and retrieval routes
"""
import os
import shutil
import uuid
from uuid import UUID
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query
from sqlalchemy import nulls_last
from sqlalchemy.orm import Session

from database import get_db
from models import Candidate, Job
from schemas import CandidateResponse
from services.parser import extract_text_from_pdf, extract_text_from_docx, parse_resume

router = APIRouter()

UPLOAD_DIR = "uploads"
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


@router.post("/upload")
async def upload_resumes(
    files: List[UploadFile] = File(...),
    job_id: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Accept multiple resume files, parse them, store candidates in DB.
    Returns list of created candidate IDs.
    """
    try:
        # Validate job_id
        job_uuid = UUID(job_id)
        job = db.query(Job).filter(Job.id == job_uuid).first()
        if not job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        created_candidates = []

        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                continue

            # Save file to disk
            file_id = str(uuid.uuid4())
            safe_filename = f"{file_id}{ext}"
            file_path = os.path.join(UPLOAD_DIR, safe_filename)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # Extract text based on file type
            if ext == ".pdf":
                raw_text = extract_text_from_pdf(file_path)
            else:
                raw_text = extract_text_from_docx(file_path)

            if not raw_text or raw_text.strip() == "":
                print(f"[Upload] No text extracted from {file.filename}")
                continue

            # Parse extracted text with job's required skills
            parsed = parse_resume(raw_text, job.required_skills)
            
            parsed_email = parsed.get("email")
            parsed_name = parsed.get("name")
            parsed_phone = parsed.get("phone")
            target_job_id = job_uuid

            # Duplicate check
            is_duplicate = False
            if parsed_email:
                if db.query(Candidate).filter(
                    Candidate.job_id == target_job_id,
                    Candidate.email == parsed_email
                ).first():
                    is_duplicate = True
                    print(f"Duplicate skipped: {parsed_email}")
            else:
                if parsed_name and parsed_phone:
                    if db.query(Candidate).filter(
                        Candidate.job_id == target_job_id,
                        Candidate.name == parsed_name,
                        Candidate.phone == parsed_phone
                    ).first():
                        is_duplicate = True
                        print(f"Duplicate skipped: {parsed_name}")
                    
            if is_duplicate:
                continue

            # Store candidate in DB
            candidate = Candidate(
                name=parsed.get("name") or "Unknown",
                email=parsed.get("email"),
                phone=parsed.get("phone"),
                skills=parsed.get("skills") or [],
                education=parsed.get("education"),
                experience=parsed.get("experience"),
                resume_url=f"/uploads/{safe_filename}",
                matched_skills=[],
                missing_skills=[],
                job_id=target_job_id,
            )
            db.add(candidate)
            db.commit()
            db.refresh(candidate)
            created_candidates.append(str(candidate.id))

        skipped = len(files) - len(created_candidates)
        msg = f"{len(created_candidates)} resume(s) uploaded and parsed."
        if skipped > 0:
            msg += f" {skipped} duplicate resume(s) skipped."

        return {
            "success": True,
            "data": {"candidate_ids": created_candidates, "count": len(created_candidates), "skipped": skipped},
            "message": msg,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[Upload Error] {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/all")
async def get_all_candidates(job_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    """Return all candidates ordered by rank, optionally filtered by job_id and deduplicated by email."""
    query = db.query(Candidate)
    if job_id:
        query = query.filter(Candidate.job_id == UUID(job_id))
        
    candidates = (
        query
        .order_by(nulls_last(Candidate.rank.asc()), Candidate.match_score.desc())
        .all()
    )
    
    # Deduplicate by email if fetching all (no job_id filter)
    if not job_id:
        seen_emails = set()
        unique_cands = []
        for c in candidates:
            if c.email:
                if c.email in seen_emails:
                    continue
                seen_emails.add(c.email)
            unique_cands.append(c)
        candidates = unique_cands

    return {
        "success": True,
        "data": [CandidateResponse.model_validate(c).model_dump(mode="json") for c in candidates],
        "message": f"{len(candidates)} candidate(s) found.",
    }


@router.get("/{candidate_id}")
async def get_candidate(candidate_id: UUID, db: Session = Depends(get_db)):
    """Return a single candidate by ID."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {
        "success": True,
        "data": CandidateResponse.model_validate(candidate).model_dump(mode="json"),
        "message": "Candidate found.",
    }


@router.delete("/{candidate_id}")
async def delete_candidate(candidate_id: UUID, db: Session = Depends(get_db)):
    """Delete a candidate by ID (e.g. when rejected)."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    db.delete(candidate)
    db.commit()
    return {
        "success": True,
        "data": None,
        "message": "Candidate removed successfully.",
    }
