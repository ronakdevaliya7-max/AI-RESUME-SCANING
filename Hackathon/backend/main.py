"""
main.py — FastAPI application entry point
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from sqlalchemy.orm import Session
from database import engine, Base, SessionLocal
from routers import resume, job, match, auth
from models import Candidate


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create DB tables on startup and clean up duplicates."""
    os.makedirs("uploads", exist_ok=True)
    try:
        Base.metadata.create_all(bind=engine)
        print("[Startup] Database tables created / verified.")
        clean_duplicates()
    except Exception as e:
        print(f"[Startup WARNING] Could not connect to DB: {e}")
        print("[Startup] Update DATABASE_URL in backend/.env with your Neon connection string.")
    yield

def clean_duplicates():
    """One-time cleanup function to run at startup."""
    db: Session = SessionLocal()
    try:
        jobs = db.query(Candidate.job_id).distinct().all()
        total_deleted = 0
        for (job_id,) in jobs:
            candidates = db.query(Candidate).filter(Candidate.job_id == job_id).order_by(Candidate.id).all()
            seen = set()
            for cand in candidates:
                # Use email as key, or name+phone if no email
                key = cand.email if cand.email else f"{cand.name}|{cand.phone}"
                if key in seen:
                    db.delete(cand)
                    total_deleted += 1
                else:
                    seen.add(key)
        db.commit()
        if total_deleted > 0:
            print(f"[Startup] Cleaned up {total_deleted} existing duplicate candidate(s).")
    except Exception as e:
        print(f"[Startup WARNING] Could not clean duplicates: {e}")
    finally:
        db.close()


# ── App setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Resume Screening API",
    description="Production-ready AI-powered resume screening and candidate matching.",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static file serving for uploaded resumes ──────────────────────────────────
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router,   prefix="/api/auth",   tags=["Auth"])
app.include_router(resume.router, prefix="/api/resume", tags=["Resume"])
app.include_router(job.router,    prefix="/api/job",    tags=["Job"])
app.include_router(match.router,  prefix="/api/match",  tags=["Match"])


# ── Global exception handler ──────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "data": None, "message": str(exc)},
    )


@app.get("/", tags=["Health"])
async def root():
    return {"success": True, "data": None, "message": "AI Resume Screening API is running."}