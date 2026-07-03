"""
routers/job.py — Job description CRUD routes
"""
from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Job
from schemas import JobCreate, JobResponse

router = APIRouter()


@router.post("/add")
async def add_job(job_data: JobCreate, db: Session = Depends(get_db)):
    """Create a new job description."""
    new_job = Job(
        role_name=job_data.role_name,
        description=job_data.description,
        required_skills=job_data.required_skills,
        experience_required=job_data.experience_required,
        qualification=job_data.qualification,
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return {
        "success": True,
        "data": JobResponse.model_validate(new_job).model_dump(mode="json"),
        "message": "Job created successfully.",
    }


@router.get("/all")
async def get_all_jobs(db: Session = Depends(get_db)):
    """Return all job descriptions."""
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    return {
        "success": True,
        "data": [JobResponse.model_validate(j).model_dump(mode="json") for j in jobs],
        "message": f"{len(jobs)} job(s) found.",
    }


@router.get("/{job_id}")
async def get_job(job_id: UUID, db: Session = Depends(get_db)):
    """Return a single job by ID."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {
        "success": True,
        "data": JobResponse.model_validate(job).model_dump(mode="json"),
        "message": "Job found.",
    }
