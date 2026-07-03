"""
routers/auth.py — Router for account registration and active authentication 
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from database import get_db
from models import Recruiter
from services.auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter()

# Schemas for incoming request data
class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@router.post("/register")
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new recruiter account securely."""
    # Check if existing
    existing = db.query(Recruiter).filter(Recruiter.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
        
    hashed_pw = hash_password(payload.password)
    recruiter = Recruiter(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hashed_pw
    )
    
    db.add(recruiter)
    db.commit()
    db.refresh(recruiter)
    
    return {
        "success": True, 
        "message": "Account created successfully.", 
        "data": {"id": str(recruiter.id)}
    }

@router.post("/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate and return JWT bearer token to client."""
    recruiter = db.query(Recruiter).filter(Recruiter.email == payload.email).first()
    if not recruiter:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        
    if not verify_password(payload.password, recruiter.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        
    token_data = {"sub": recruiter.email, "id": str(recruiter.id)}
    token = create_access_token(token_data)
    
    return {
        "success": True,
        "message": "Login successful",
        "access_token": token,
        "recruiter_name": recruiter.full_name,
        "email": recruiter.email
    }

@router.get("/me")
def get_me(recruiter: Recruiter = Depends(get_current_user)):
    """Verify token dynamically and return metadata for currently active recruiter instance."""
    return {
        "success": True,
        "data": {
            "id": str(recruiter.id),
            "full_name": recruiter.full_name,
            "email": recruiter.email
        }
    }
