"""
Course Recommendation FastAPI
File: main.py

FastAPI application for course recommendations using the trained CourseRecommendationSystem.
Provides REST endpoints to get course recommendations for students.
"""

from fastapi import FastAPI, HTTPException, status, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
import logging
import hmac
import os
import re
import sqlite3
from pathlib import Path
from contextlib import asynccontextmanager

# Import your recommendation system
from course_recommender import CourseRecommendationSystem
from database import (
    SESSION_COOKIE,
    create_user,
    get_admin_user_detail,
    get_admin_users,
    get_session,
    get_user_by_email,
    initialize_database,
    issue_session,
    log_activity,
    record_recommendation,
    revoke_session,
    verify_password,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global model instance
recommender = None

class StudentProfile(BaseModel):
    """Student profile input model"""
    
    # Basic information
    gender: str = Field(..., description="Gender: M or F")
    stream: str = Field(..., description="Academic stream: Science, Commerce, or Arts")
    
    # Subject scores (0-100)
    physics: Optional[int] = Field(0, ge=0, le=100)
    chemistry: Optional[int] = Field(0, ge=0, le=100)
    mathematics: Optional[int] = Field(0, ge=0, le=100)
    biology: Optional[int] = Field(0, ge=0, le=100)
    computer_science: Optional[int] = Field(0, ge=0, le=100)
    english: Optional[int] = Field(0, ge=0, le=100)
    accountancy: Optional[int] = Field(0, ge=0, le=100)
    business_studies: Optional[int] = Field(0, ge=0, le=100)
    economics: Optional[int] = Field(0, ge=0, le=100)
    banking: Optional[int] = Field(0, ge=0, le=100)
    history: Optional[int] = Field(0, ge=0, le=100)
    political_science: Optional[int] = Field(0, ge=0, le=100)
    sociology: Optional[int] = Field(0, ge=0, le=100)
    education: Optional[int] = Field(0, ge=0, le=100)
    geography: Optional[int] = Field(0, ge=0, le=100)
    hindi: Optional[int] = Field(0, ge=0, le=100)
    bengali: Optional[int] = Field(0, ge=0, le=100)
    sanskrit: Optional[int] = Field(0, ge=0, le=100)
    environmental_studies: Optional[int] = Field(0, ge=0, le=100)
    
    # Interest levels (0-10)
    interest_physics: Optional[int] = Field(0, ge=0, le=10)
    interest_chemistry: Optional[int] = Field(0, ge=0, le=10)
    interest_mathematics: Optional[int] = Field(0, ge=0, le=10)
    interest_biology: Optional[int] = Field(0, ge=0, le=10)
    interest_computer_science: Optional[int] = Field(0, ge=0, le=10)
    interest_english: Optional[int] = Field(0, ge=0, le=10)
    interest_accountancy: Optional[int] = Field(0, ge=0, le=10)
    interest_business_studies: Optional[int] = Field(0, ge=0, le=10)
    interest_economics: Optional[int] = Field(0, ge=0, le=10)
    interest_banking: Optional[int] = Field(0, ge=0, le=10)
    interest_history: Optional[int] = Field(0, ge=0, le=10)
    interest_political_science: Optional[int] = Field(0, ge=0, le=10)
    interest_sociology: Optional[int] = Field(0, ge=0, le=10)
    interest_education: Optional[int] = Field(0, ge=0, le=10)
    interest_geography: Optional[int] = Field(0, ge=0, le=10)
    interest_hindi: Optional[int] = Field(0, ge=0, le=10)
    interest_bengali: Optional[int] = Field(0, ge=0, le=10)
    interest_sanskrit: Optional[int] = Field(0, ge=0, le=10)
    interest_environmental_studies: Optional[int] = Field(0, ge=0, le=10)
    
    # Aptitude scores (0-10)
    analytical: Optional[int] = Field(0, ge=0, le=10)
    verbal: Optional[int] = Field(0, ge=0, le=10)
    creativity: Optional[int] = Field(0, ge=0, le=10)
    numerical: Optional[int] = Field(0, ge=0, le=10)

    # Knowledge assessment
    knowledge_score: Optional[int] = Field(0, ge=0, le=10)
    knowledge_completed: Optional[bool] = Field(False)
    quiz_answers: Optional[Dict[str, str]] = Field(default_factory=dict)
    
    @field_validator('gender')
    @classmethod
    def validate_gender(cls, v):
        if v.upper() not in ['M', 'F']:
            raise ValueError('Gender must be M or F')
        return v.upper()
    
    @field_validator('stream')
    @classmethod
    def validate_stream(cls, v):
        if v.title() not in ['Science', 'Commerce', 'Arts']:
            raise ValueError('Stream must be Science, Commerce, or Arts')
        return v.title()

class SignupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=256)
    consent: bool = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Name is required")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value

class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value

class AdminLoginRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=256)

class CourseRecommendation(BaseModel):
    """Single course recommendation"""
    course: str = Field(..., description="Course name")
    score: float = Field(..., description="Recommendation score")

class RecommendationResponse(BaseModel):
    """API response model for recommendations"""
    success: bool = Field(..., description="Request success status")
    student_info: Dict[str, Any] = Field(..., description="Student profile summary")
    recommendations: List[CourseRecommendation] = Field(..., description="Course recommendations")
    total_courses: int = Field(..., description="Number of recommendations returned")

class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = Field(False, description="Request success status")
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Error details")

def load_model():
    """Load the trained recommendation model"""
    global recommender
    
    try:
        model_path = Path(__file__).resolve().parent / "course_recommendation_model.pkl"
        if not model_path.exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        recommender = CourseRecommendationSystem()
        recommender.load_model(str(model_path))
        logger.info("Model loaded successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to load model: {str(e)}")
        return False

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize local storage and load model on startup."""
    initialize_database()
    success = load_model()
    if not success:
        logger.warning("API started without model - predictions will fail")
    yield

# FastAPI app instance
app = FastAPI(
    title="Course Recommendation API",
    description="AI-powered course recommendation system for students",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def set_session_cookie(response: Response, token: str):
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=7 * 24 * 60 * 60,
        httponly=True,
        secure=os.environ.get("CAREE_COOKIE_SECURE") == "1",
        samesite="strict",
        path="/",
    )

def require_admin(request: Request) -> dict[str, Any]:
    user = get_session(request.cookies.get(SESSION_COOKIE))
    if user is None or user["role"] != "admin":
        raise HTTPException(status_code=401, detail="Administrator login required")
    return user

@app.post("/auth/signup", tags=["Authentication"])
async def signup(payload: SignupRequest, response: Response):
    if not payload.consent:
        raise HTTPException(
            status_code=400,
            detail="Consent is required to create an account and save activity.",
        )
    try:
        user = create_user(
            payload.name,
            payload.email,
            payload.password,
            pd.Timestamp.now(tz="UTC").isoformat(),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    log_activity(user["id"], "signup", {"consent_recorded": True})
    set_session_cookie(response, issue_session(user["id"], "user"))
    return {"authenticated": True, "user": user}

@app.post("/auth/login", tags=["Authentication"])
async def login(payload: LoginRequest, response: Response):
    user_record = get_user_by_email(payload.email)
    if user_record is None or not verify_password(
        payload.password, user_record["password_salt"], user_record["password_hash"]
    ):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")

    user = {
        "id": user_record["id"],
        "name": user_record["name"],
        "email": user_record["email"],
        "role": "user",
    }
    log_activity(user["id"], "login", {})
    set_session_cookie(response, issue_session(user["id"], "user"))
    return {"authenticated": True, "user": user}

@app.post("/admin/login", tags=["Administration"])
async def admin_login(payload: AdminLoginRequest, response: Response):
    configured_password = os.environ.get("CAREE_ADMIN_PASSWORD", "")
    if not configured_password:
        raise HTTPException(
            status_code=503,
            detail="Admin login is not configured. Set CAREE_ADMIN_PASSWORD and restart the app.",
        )
    if not hmac.compare_digest(payload.password, configured_password):
        raise HTTPException(status_code=401, detail="Administrator password is incorrect")

    set_session_cookie(response, issue_session(None, "admin"))
    return {
        "authenticated": True,
        "user": {"id": None, "name": "Administrator", "email": None, "role": "admin"},
    }

@app.get("/auth/me", tags=["Authentication"])
async def auth_me(request: Request):
    user = get_session(request.cookies.get(SESSION_COOKIE))
    return {"authenticated": user is not None, "user": user}

@app.post("/auth/logout", tags=["Authentication"])
async def logout(request: Request, response: Response):
    revoke_session(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/", samesite="strict")
    return {"authenticated": False}

@app.get("/admin/users", tags=["Administration"])
async def admin_users(request: Request):
    require_admin(request)
    users = get_admin_users()
    return {"total_users": len(users), "users": users}

@app.get("/admin/users/{user_id}", tags=["Administration"])
async def admin_user_detail(user_id: int, request: Request):
    require_admin(request)
    result = get_admin_user_detail(user_id)
    if result is None:
        raise HTTPException(status_code=404, detail="User not found")
    return result

@app.get("/", tags=["Health Check"])
async def root():
    """Root endpoint - API health check"""
    if frontend_dist.exists():
        return FileResponse(frontend_dist / "index.html")

    model_status = "loaded" if recommender is not None else "not loaded"
    return {
        "message": "Course Recommendation API",
        "status": "running",
        "model_status": model_status,
        "version": "1.0.0"
    }

@app.get("/health", tags=["Health Check"])
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "model_loaded": recommender is not None,
        "timestamp": pd.Timestamp.now().isoformat()
    }

@app.post("/recommend", 
          response_model=RecommendationResponse,
          responses={
              400: {"model": ErrorResponse},
              500: {"model": ErrorResponse}
          },
          tags=["Recommendations"])
async def get_recommendations(
    student: StudentProfile,
    request: Request,
    top_k: int = Query(5, ge=1, le=20, description="Number of recommendations to return"),
    filter_by_stream: bool = Query(True, description="Filter courses by student's stream")
):
    """
    Get course recommendations for a student
    
    - **student**: Student profile with scores and interests
    - **top_k**: Number of top recommendations to return (1-20)
    - **filter_by_stream**: Whether to filter by student's academic stream
    """
    
    if recommender is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Recommendation model not loaded"
        )
    
    try:
        # Convert Pydantic model to dictionary
        student_profile = student.model_dump()
        
        # Get recommendations
        recommendations_df = recommender.predict_for_student(
            student_profile, 
            top_k=top_k, 
            filter_by_stream=filter_by_stream
        )
        
        # Convert to response format
        recommendations = [
            CourseRecommendation(
                course=row['Course'],
                score=float(row['Score'])
            )
            for _, row in recommendations_df.iterrows()
        ]
        
        signed_in_user = get_session(request.cookies.get(SESSION_COOKIE))
        if signed_in_user and signed_in_user["role"] == "user":
            knowledge_score = student.knowledge_score or 0
            recommendation_history = []
            for item in recommendations:
                model_match = max(0, int((item.score + 1) * 50 + 0.5))
                displayed_match = (
                    int((model_match * 0.75) + ((knowledge_score / 10) * 25) + 0.5)
                    if student.knowledge_completed
                    else model_match
                )
                recommendation_history.append({
                    **item.model_dump(),
                    "profile_match_percent": model_match,
                    "displayed_match_percent": displayed_match,
                })
            record_recommendation(
                signed_in_user["id"],
                student_profile,
                student.quiz_answers or {},
                {"top_k": top_k, "filter_by_stream": filter_by_stream},
                recommendation_history,
            )

        # Create student info summary
        student_info = {
            "gender": student.gender,
            "stream": student.stream,
            "filter_by_stream": filter_by_stream,
            "knowledge_score": student.knowledge_score or 0,
            "knowledge_completed": student.knowledge_completed or False,
            "key_subjects": get_key_subjects(student_profile),
            "top_interests": get_top_interests(student_profile),
            "aptitude_strengths": get_aptitude_strengths(student_profile)
        }
        
        return RecommendationResponse(
            success=True,
            student_info=student_info,
            recommendations=recommendations,
            total_courses=len(recommendations)
        )
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating recommendations: {str(e)}"
        )

@app.post("/recommend/batch",
          tags=["Recommendations"])
async def get_batch_recommendations(
    students: List[StudentProfile],
    top_k: int = Query(3, ge=1, le=10, description="Number of recommendations per student"),
    filter_by_stream: bool = Query(True, description="Filter courses by student's stream")
):
    """
    Get recommendations for multiple students at once
    
    - **students**: List of student profiles
    - **top_k**: Number of recommendations per student
    """
    
    if recommender is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Recommendation model not loaded"
        )
    
    if len(students) > 50:  # Limit batch size
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 50 students per batch"
        )
    
    try:
        results = []
        
        for i, student in enumerate(students):
            student_profile = student.model_dump()
            
            recommendations_df = recommender.predict_for_student(
                student_profile, 
                top_k=top_k,
                filter_by_stream=filter_by_stream
            )
            
            recommendations = [
                {"course": row['Course'], "score": float(row['Score'])}
                for _, row in recommendations_df.iterrows()
            ]
            
            results.append({
                "student_index": i,
                "gender": student.gender,
                "stream": student.stream,
                "recommendations": recommendations
            })
        
        return {
            "success": True,
            "total_students": len(students),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing batch: {str(e)}"
        )

@app.get("/courses", tags=["Information"])
async def get_available_courses():
    """Get list of all available courses"""
    
    if recommender is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Recommendation model not loaded"
        )
    
    try:
        courses = recommender.course_le.classes_.tolist()
        
        # Group by stream
        course_streams = {}
        for course in courses:
            stream = recommender.course_prefix(course)
            if stream not in course_streams:
                course_streams[stream] = []
            course_streams[stream].append(course)
        
        return {
            "success": True,
            "total_courses": len(courses),
            "all_courses": courses,
            "by_stream": course_streams
        }
        
    except Exception as e:
        logger.error(f"Error getting courses: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving courses: {str(e)}"
        )

@app.get("/model/info", tags=["Model Information"])
async def get_model_info():
    """Get information about the loaded model"""
    
    if recommender is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Recommendation model not loaded"
        )
    
    try:
        feature_importance = recommender.get_feature_importance(top_n=10)
        
        return {
            "success": True,
            "model_type": "LightGBM Ranker",
            "features_count": len(recommender.feature_cols),
            "student_features_count": len(recommender.student_features),
            "use_subject_penalties": recommender.use_subject_penalties,
            "penalty_strength": recommender.penalty_strength,
            "bonus_strength": recommender.bonus_strength,
            "top_features": feature_importance.head(10).to_dict('records') if feature_importance is not None else []
        }
        
    except Exception as e:
        logger.error(f"Error getting model info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving model info: {str(e)}"
        )

# Helper functions
def get_key_subjects(profile: dict) -> list:
    """Get subjects with highest scores"""
    subject_scores = {
        k: v for k, v in profile.items() 
        if not k.startswith('interest_')
        and k not in [
            'gender', 'stream', 'analytical', 'verbal', 'creativity', 'numerical',
            'knowledge_score', 'knowledge_completed', 'quiz_answers'
        ]
        and isinstance(v, (int, float))
        and not isinstance(v, bool)
        and v > 0
    }
    
    # Sort by score and return top 3
    sorted_subjects = sorted(subject_scores.items(), key=lambda x: x[1], reverse=True)
    return [{"subject": k, "score": v} for k, v in sorted_subjects[:3]]

def get_top_interests(profile: dict) -> list:
    """Get highest interest subjects"""
    interests = {
        k.replace('interest_', ''): v for k, v in profile.items() 
        if k.startswith('interest_') and v > 0
    }
    
    sorted_interests = sorted(interests.items(), key=lambda x: x[1], reverse=True)
    return [{"subject": k, "interest": v} for k, v in sorted_interests[:3]]

def get_aptitude_strengths(profile: dict) -> list:
    """Get strongest aptitude areas"""
    aptitudes = {
        k: v for k, v in profile.items() 
        if k in ['analytical', 'verbal', 'creativity', 'numerical'] and v > 0
    }
    
    sorted_aptitudes = sorted(aptitudes.items(), key=lambda x: x[1], reverse=True)
    return [{"aptitude": k, "score": v} for k, v in sorted_aptitudes]

# Example usage endpoint
@app.get("/example", tags=["Examples"])
async def get_example_student():
    """Get an example student profile for testing"""
    return {
        "example_student": {
            "gender": "M",
            "stream": "Science",
            "physics": 85,
            "chemistry": 78,
            "mathematics": 92,
            "biology": 70,
            "computer_science": 80,
            "english": 75,
            "interest_physics": 8,
            "interest_chemistry": 6,
            "interest_mathematics": 9,
            "interest_biology": 5,
            "interest_computer_science": 7,
            "interest_english": 6,
            "analytical": 8,
            "verbal": 6,
            "creativity": 7,
            "numerical": 9
        },
        "api_usage": {
            "endpoint": "POST /recommend",
            "description": "Send the example student data to get recommendations"
        }
    }

frontend_dist = Path(__file__).resolve().parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)