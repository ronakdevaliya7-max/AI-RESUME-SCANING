"""
models.py — SQLAlchemy ORM models for candidates and jobs
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, Text, Enum, ForeignKey,
    DateTime, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    role_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, nullable=False, default=list)      # list of strings
    experience_required = Column(String(100), nullable=True)
    qualification = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    candidates = relationship("Candidate", back_populates="job", cascade="all, delete-orphan")


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    skills = Column(JSON, nullable=False, default=list)               # list of strings
    education = Column(Text, nullable=True)
    experience = Column(String(100), nullable=True)
    resume_url = Column(String(500), nullable=True)
    match_score = Column(Float, nullable=True, default=0.0)
    matched_skills = Column(JSON, nullable=False, default=list)       # list of strings
    missing_skills = Column(JSON, nullable=False, default=list)       # list of strings
    status = Column(
        Enum("Shortlisted", "Consider", "Reject", name="candidate_status"),
        nullable=True,
        default="Reject"
    )
    rank = Column(Integer, nullable=True)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    job = relationship("Job", back_populates="candidates")

class Recruiter(Base):
    __tablename__ = "recruiters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
