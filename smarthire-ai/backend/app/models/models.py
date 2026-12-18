"""Database models covering all 15 required SmartHire AI tables."""
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. Users
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    reset_token = Column(String(128), nullable=True)
    reset_token_expires = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_matches = relationship("JobMatch", back_populates="user", cascade="all, delete-orphan")
    skill_gap_reports = relationship("SkillGapReport", back_populates="user", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    interview_questions = relationship("InterviewQuestion", back_populates="user", cascade="all, delete-orphan")
    career_roadmaps = relationship("CareerRoadmap", back_populates="user", cascade="all, delete-orphan")
    agent_logs = relationship("AIAgentExecutionLog", back_populates="user", cascade="all, delete-orphan")


# 2. Student Profiles
class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    phone = Column(String(30), default="")
    college = Column(String(200), default="")
    degree = Column(String(120), default="B.Tech")
    branch = Column(String(120), default="Computer Science")
    semester = Column(String(40), default="7th Semester")
    graduation_year = Column(Integer, default=2027)
    cgpa = Column(Float, nullable=True)
    experience_years = Column(Float, default=0.0)
    bio = Column(Text, default="")
    github_url = Column(String(255), default="")
    linkedin_url = Column(String(255), default="")
    portfolio_url = Column(String(255), default="")

    programming_languages = Column(JSON, default=list)
    soft_skills = Column(JSON, default=list)
    projects = Column(JSON, default=list)          # [{title, description, tech_stack, url}]
    certifications = Column(JSON, default=list)    # [{name, issuer, year, url}]
    career_interests = Column(JSON, default=list)
    preferred_locations = Column(JSON, default=list)
    preferred_roles = Column(JSON, default=list)
    recommended_paths = Column(JSON, default=list)
    structured_summary = Column(Text, default="")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")
    skills = relationship("Skill", back_populates="profile", cascade="all, delete-orphan")


# 3. Skills
class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (
        UniqueConstraint("profile_id", "name", name="uq_profile_skill_name"),
        Index("ix_skills_profile_category", "profile_id", "category"),
    )

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    category = Column(String(60), default="technical")  # technical, language, framework, tool, soft
    proficiency = Column(Integer, default=70)            # 0 - 100
    years_used = Column(Float, default=0.5)
    verified_from_resume = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    profile = relationship("StudentProfile", back_populates="skills")


# 4. Resumes
class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    extracted_text = Column(Text, nullable=False)
    parsed_data = Column(JSON, default=dict)       # sections, skills_found, contact_detected, word_count
    ats_score = Column(Float, default=0.0)
    structure_score = Column(Float, default=0.0)
    suggestions = Column(JSON, default=list)
    is_primary = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="resumes")


# 5. Jobs
class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_external_provider", "external_id", "source_provider"),
        Index("ix_jobs_category_type", "experience_category", "job_type"),
    )

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(180), nullable=True, index=True)
    source_provider = Column(String(60), default="demo_catalog", nullable=False)  # adzuna, jsearch, remotive, demo_catalog, manual
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(200), nullable=False, index=True)
    location = Column(String(180), default="Remote", index=True)
    is_remote = Column(Boolean, default=False)
    job_type = Column(String(60), default="Full-time")  # Internship, Full-time, Part-time, Contract
    experience_category = Column(String(60), default="Fresher")  # Internship, Fresher, Experienced
    min_experience_years = Column(Float, default=0.0)
    salary_display = Column(String(120), default="Not Disclosed")
    apply_url = Column(String(1000), default="")
    description = Column(Text, nullable=False)
    posted_at = Column(String(80), default="")
    ai_summary = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    requirements = relationship("JobRequirement", back_populates="job", uselist=False, cascade="all, delete-orphan")
    matches = relationship("JobMatch", back_populates="job", cascade="all, delete-orphan")
    skill_gap_reports = relationship("SkillGapReport", back_populates="job", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")


# 6. Job Requirements
class JobRequirement(Base):
    __tablename__ = "job_requirements"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    required_skills = Column(JSON, default=list)
    preferred_skills = Column(JSON, default=list)
    tools_and_frameworks = Column(JSON, default=list)
    qualifications = Column(JSON, default=list)
    responsibilities = Column(JSON, default=list)
    keywords = Column(JSON, default=list)
    experience_summary = Column(String(255), default="")
    simplified_explanation = Column(Text, default="")
    analysis_mode = Column(String(40), default="deterministic")  # gemini_ai or deterministic
    analyzed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    job = relationship("Job", back_populates="requirements")


# 7. Job Matches
class JobMatch(Base):
    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_user_job_match"),
        Index("ix_job_matches_user_score", "user_id", "compatibility_score"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    compatibility_score = Column(Float, nullable=False)
    skill_score = Column(Float, default=0.0)
    education_score = Column(Float, default=0.0)
    experience_score = Column(Float, default=0.0)
    interest_score = Column(Float, default=0.0)
    location_score = Column(Float, default=0.0)
    matching_skills = Column(JSON, default=list)
    partial_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    explanation = Column(Text, default="")
    is_saved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="job_matches")
    job = relationship("Job", back_populates="matches")


# 8. Skill Gap Reports
class SkillGapReport(Base):
    __tablename__ = "skill_gap_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=True, index=True)
    target_role = Column(String(180), default="")
    compatibility_percentage = Column(Float, default=0.0)
    matching_skills = Column(JSON, default=list)
    partial_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    learning_priorities = Column(JSON, default=list)  # [{skill, priority, reason, estimated_hours, completed}]
    recommended_resources = Column(JSON, default=list) # [{skill, title, platform, url, completed}]
    summary = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="skill_gap_reports")
    job = relationship("Job", back_populates="skill_gap_reports")


# 9. Applications
class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        Index("ix_applications_user_status", "user_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    company_name = Column(String(200), nullable=False)
    role_title = Column(String(255), nullable=False)
    location = Column(String(180), default="")
    apply_url = Column(String(1000), default="")
    status = Column(String(40), default="Saved", nullable=False)  # Saved, Applied, Assessment, Interview, Selected, Rejected
    applied_date = Column(DateTime(timezone=True), nullable=True)
    deadline_date = Column(DateTime(timezone=True), nullable=True)
    compatibility_score = Column(Float, nullable=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="applications")
    job = relationship("Job", back_populates="applications")
    interviews = relationship("Interview", back_populates="application", cascade="all, delete-orphan")


# 10. Interviews
class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    round_name = Column(String(120), default="Technical Round 1")
    interview_type = Column(String(60), default="Technical")  # Technical, HR, Coding, System Design
    scheduled_at = Column(DateTime(timezone=True), nullable=False, index=True)
    meeting_link = Column(String(500), default="")
    status = Column(String(40), default="Scheduled")  # Scheduled, Completed, Cancelled
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    application = relationship("Application", back_populates="interviews")


# 11. Notifications
class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_read", "user_id", "is_read"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(50), default="reminder")  # interview, deadline, agent, recommendation, reminder
    due_at = Column(DateTime(timezone=True), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    action_url = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


# 12. Interview Questions
class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    role_title = Column(String(200), default="Software Engineer")
    question_type = Column(String(40), default="Technical")  # Technical, HR
    difficulty = Column(String(30), default="Medium")
    topic = Column(String(120), default="General")
    question_text = Column(Text, nullable=False)
    model_answer = Column(Text, nullable=False)
    explanation = Column(Text, default="")
    expected_keywords = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="interview_questions")
    responses = relationship("InterviewResponse", back_populates="question", cascade="all, delete-orphan")


# 13. Interview Responses
class InterviewResponse(Base):
    __tablename__ = "interview_responses"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("interview_questions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    user_answer = Column(Text, nullable=False)
    score = Column(Float, default=0.0)  # 0 - 100
    feedback = Column(Text, default="")
    weak_areas = Column(JSON, default=list)
    improvement_tips = Column(JSON, default=list)
    evaluated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    question = relationship("InterviewQuestion", back_populates="responses")


# 14. Career Roadmaps
class CareerRoadmap(Base):
    __tablename__ = "career_roadmaps"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role = Column(String(180), nullable=False)
    horizon_days = Column(Integer, default=30)  # 30, 60, 90
    plan_30 = Column(JSON, default=list)
    plan_60 = Column(JSON, default=list)
    plan_90 = Column(JSON, default=list)
    weekly_actions = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    readiness_score = Column(Float, default=0.0)
    readiness_breakdown = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="career_roadmaps")


# 15. AI Agent Execution Logs
class AIAgentExecutionLog(Base):
    __tablename__ = "ai_agent_execution_logs"
    __table_args__ = (
        Index("ix_agent_logs_user_created", "user_id", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    workflow_id = Column(String(64), nullable=False, index=True)
    agent_name = Column(String(100), nullable=False)
    action = Column(String(150), nullable=False)
    status = Column(String(30), default="completed")  # started, completed, failed, skipped
    mode = Column(String(40), default="deterministic_demo")  # gemini_ai, deterministic_demo, hybrid
    input_summary = Column(JSON, default=dict)
    output_summary = Column(JSON, default=dict)
    error_message = Column(Text, default="")
    duration_ms = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="agent_logs")
