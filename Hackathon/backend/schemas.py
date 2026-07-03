"""
schemas.py — Pydantic schemas for request/response validation
"""
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr


# ── Job Schemas ──────────────────────────────────────────────────────────────

class JobCreate(BaseModel):
    role_name: str
    description: str
    required_skills: List[str]
    experience_required: Optional[str] = None
    qualification: Optional[str] = None


class JobResponse(BaseModel):
    id: UUID
    role_name: str
    description: str
    required_skills: List[str]
    experience_required: Optional[str]
    qualification: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Candidate Schemas ─────────────────────────────────────────────────────────

class CandidateResponse(BaseModel):
    id: UUID
    name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    skills: List[str]
    education: Optional[str]
    experience: Optional[str]
    resume_url: Optional[str]
    match_score: Optional[float]
    matched_skills: List[str]
    missing_skills: List[str]
    status: Optional[str]
    rank: Optional[int]
    job_id: Optional[UUID]
    created_at: datetime

    class Config:
        from_attributes = True


class CandidateList(BaseModel):
    id: UUID
    name: Optional[str]
    email: Optional[str]
    match_score: Optional[float]
    matched_skills: List[str]
    missing_skills: List[str]
    status: Optional[str]
    rank: Optional[int]
    job_id: Optional[UUID]

    class Config:
        from_attributes = True


# ── Standard API Response Wrapper ─────────────────────────────────────────────

class APIResponse(BaseModel):
    success: bool
    data: Optional[object] = None
    message: str
