"""Pydantic v2 schemas for request validation and API responses."""
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Profile & Skills ---
class SkillIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category: Literal["technical", "language", "framework", "tool", "soft"] = "technical"
    proficiency: int = Field(70, ge=0, le=100)
    years_used: float = Field(0.5, ge=0.0, le=20.0)


class SkillOut(SkillIn):
    id: int
    verified_from_resume: bool = False

    model_config = {"from_attributes": True}


class ProjectItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    description: str = ""
    tech_stack: List[str] = Field(default_factory=list)
    url: str = ""


class CertificationItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    issuer: str = ""
    year: Optional[int] = None
    url: str = ""


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    college: Optional[str] = Field(None, max_length=200)
    degree: Optional[str] = Field(None, max_length=120)
    branch: Optional[str] = Field(None, max_length=120)
    semester: Optional[str] = Field(None, max_length=40)
    graduation_year: Optional[int] = Field(None, ge=2000, le=2035)
    cgpa: Optional[float] = Field(None, ge=0.0, le=10.0)
    experience_years: Optional[float] = Field(None, ge=0.0, le=30.0)
    bio: Optional[str] = Field(None, max_length=2000)
    github_url: Optional[str] = Field(None, max_length=255)
    linkedin_url: Optional[str] = Field(None, max_length=255)
    portfolio_url: Optional[str] = Field(None, max_length=255)
    programming_languages: Optional[List[str]] = None
    soft_skills: Optional[List[str]] = None
    projects: Optional[List[ProjectItem]] = None
    certifications: Optional[List[CertificationItem]] = None
    career_interests: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    preferred_roles: Optional[List[str]] = None


class ProfileOut(BaseModel):
    id: int
    user_id: int
    full_name: str = ""
    email: str = ""
    phone: str = ""
    college: str = ""
    degree: str = ""
    branch: str = ""
    semester: str = ""
    graduation_year: int = 2027
    cgpa: Optional[float] = None
    experience_years: float = 0.0
    bio: str = ""
    github_url: str = ""
    linkedin_url: str = ""
    portfolio_url: str = ""
    programming_languages: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[Dict[str, Any]] = Field(default_factory=list)
    career_interests: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    preferred_roles: List[str] = Field(default_factory=list)
    recommended_paths: List[Dict[str, Any]] = Field(default_factory=list)
    structured_summary: str = ""
    skills: List[SkillOut] = Field(default_factory=list)


# --- Jobs & Analysis ---
class JobSearchRequest(BaseModel):
    query: str = Field("", max_length=200)
    location: str = Field("", max_length=120)
    company: str = Field("", max_length=120)
    job_type: str = Field("", max_length=60)  # Internship, Full-time, etc.
    experience_category: str = Field("", max_length=60)  # Internship, Fresher, Experienced
    remote_only: bool = False
    provider: str = Field("auto", max_length=40)  # auto, adzuna, jsearch, remotive, demo_catalog
    limit: int = Field(20, ge=1, le=50)


class JobCreateManual(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    company: str = Field(..., min_length=1, max_length=200)
    location: str = "Remote"
    job_type: str = "Full-time"
    experience_category: str = "Fresher"
    min_experience_years: float = 0.0
    salary_display: str = "Not Disclosed"
    apply_url: str = ""
    description: str = Field(..., min_length=20)


class JobRequirementOut(BaseModel):
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    tools_and_frameworks: List[str] = Field(default_factory=list)
    qualifications: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    experience_summary: str = ""
    simplified_explanation: str = ""
    analysis_mode: str = "deterministic"

    model_config = {"from_attributes": True}


class JobMatchSummary(BaseModel):
    compatibility_score: float = 0.0
    skill_score: float = 0.0
    education_score: float = 0.0
    experience_score: float = 0.0
    interest_score: float = 0.0
    location_score: float = 0.0
    matching_skills: List[str] = Field(default_factory=list)
    partial_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    explanation: str = ""
    is_saved: bool = False


class JobOut(BaseModel):
    id: int
    external_id: Optional[str] = None
    source_provider: str
    title: str
    company: str
    location: str
    is_remote: bool
    job_type: str
    experience_category: str
    min_experience_years: float
    salary_display: str
    apply_url: str
    description: str
    posted_at: str
    ai_summary: str = ""
    requirements: Optional[JobRequirementOut] = None
    match: Optional[JobMatchSummary] = None


# --- Resume ---
class ResumeOut(BaseModel):
    id: int
    filename: str
    file_size_bytes: int
    extracted_text: str
    parsed_data: Dict[str, Any]
    ats_score: float
    structure_score: float
    suggestions: List[Dict[str, Any]]
    is_primary: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ResumeTailorRequest(BaseModel):
    resume_id: int
    job_id: int


# --- Skill Gap & Roadmap ---
class SkillGapRequest(BaseModel):
    job_id: Optional[int] = None
    target_role: str = ""


class ResourceToggleRequest(BaseModel):
    report_id: int
    resource_index: int
    completed: bool


class RoadmapRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=180)
    horizon_days: Literal[30, 60, 90] = 30


# --- Interview ---
class InterviewGenerateRequest(BaseModel):
    job_id: Optional[int] = None
    role_title: str = "Software Engineer"
    question_type: Literal["Technical", "HR", "Mixed"] = "Mixed"
    difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
    count: int = Field(5, ge=1, le=12)


class InterviewEvaluateRequest(BaseModel):
    question_id: int
    user_answer: str = Field(..., min_length=5, max_length=5000)


# --- Applications & Interviews ---
class ApplicationCreate(BaseModel):
    job_id: Optional[int] = None
    company_name: str = Field(..., min_length=1, max_length=200)
    role_title: str = Field(..., min_length=1, max_length=255)
    location: str = ""
    apply_url: str = ""
    status: Literal["Saved", "Applied", "Assessment", "Interview", "Selected", "Rejected"] = "Saved"
    deadline_date: Optional[datetime] = None
    compatibility_score: Optional[float] = None
    notes: str = ""
    confirmed: bool = False  # Confirmation gate if marking as externally submitted


class ApplicationUpdate(BaseModel):
    status: Optional[Literal["Saved", "Applied", "Assessment", "Interview", "Selected", "Rejected"]] = None
    deadline_date: Optional[datetime] = None
    notes: Optional[str] = None
    location: Optional[str] = None
    confirmed: bool = False


class ScheduleInterviewCreate(BaseModel):
    application_id: int
    round_name: str = "Technical Round 1"
    interview_type: Literal["Technical", "HR", "Coding", "System Design"] = "Technical"
    scheduled_at: datetime
    meeting_link: str = ""
    notes: str = ""


# --- Chatbot & Workflows ---
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    job_id: Optional[int] = None
    history: List[Dict[str, str]] = Field(default_factory=list)


class AutonomousWorkflowRequest(BaseModel):
    workflow_type: Literal["find_internships", "prepare_interview", "full_career_audit"]
    query: str = ""
    job_id: Optional[int] = None
    confirmed: bool = False


class EmailDraftRequest(BaseModel):
    application_id: int
    recipient_email: EmailStr
    purpose: Literal["follow_up", "thank_you", "application_cover"] = "follow_up"
    confirmed: bool = False
