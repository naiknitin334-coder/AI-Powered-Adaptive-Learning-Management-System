"""Multi-Agent Orchestrator workflows, execution logs, and Dashboard analytics endpoint."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.config import get_settings
from app.database import get_db
from app.models import (
    AIAgentExecutionLog,
    Application,
    Interview,
    InterviewResponse,
    Job,
    JobMatch,
    Notification,
    Resume,
    StudentProfile,
    User,
)
from app.schemas import AutonomousWorkflowRequest
from app.services.job_service import job_service
from app.services.matching_service import calculate_placement_readiness
from app.utils.security import get_current_user


router = APIRouter(prefix="/agents", tags=["Multi-Agent Orchestrator"])
settings = get_settings()


@router.post("/workflow")
def run_autonomous_workflow(
    payload: AutonomousWorkflowRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return orchestrator.execute_autonomous_workflow(
            db=db,
            user_id=current_user.id,
            workflow_type=payload.workflow_type,
            query=payload.query,
            job_id=payload.job_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/logs")
def get_agent_execution_logs(
    limit: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AIAgentExecutionLog)
        .filter(AIAgentExecutionLog.user_id == current_user.id)
        .order_by(AIAgentExecutionLog.created_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    return {"logs": logs}


@router.get("/dashboard-overview")
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.created_at.desc()).all()
    matches = db.query(JobMatch).filter(JobMatch.user_id == current_user.id).order_by(JobMatch.compatibility_score.desc()).all()
    apps = db.query(Application).filter(Application.user_id == current_user.id).all()
    interviews = db.query(Interview).filter(Interview.user_id == current_user.id, Interview.status == "Scheduled").all()
    responses = db.query(InterviewResponse).filter(InterviewResponse.user_id == current_user.id).all()
    recent_logs = (
        db.query(AIAgentExecutionLog)
        .filter(AIAgentExecutionLog.user_id == current_user.id)
        .order_by(AIAgentExecutionLog.created_at.desc())
        .limit(8)
        .all()
    )
    unread_notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .count()
    )

    total_jobs_discovered = db.query(Job).count()
    recommended_jobs = [m for m in matches if m.compatibility_score >= 55.0]
    submitted_apps = [a for a in apps if a.status in ("Applied", "Assessment", "Interview", "Selected", "Rejected")]
    avg_compat = round(sum(m.compatibility_score for m in matches) / len(matches), 1) if matches else 0.0
    readiness = calculate_placement_readiness(profile, resumes, matches, responses)

    skills = profile.skills if profile else []
    avg_skill_prof = round(sum(s.proficiency for s in skills) / len(skills), 1) if skills else 0.0
    preferred_roles = (profile.preferred_roles or []) if profile else []
    preferred_locations = (profile.preferred_locations or []) if profile else []
    target_role = preferred_roles[0] if preferred_roles else "Software & AI Engineer"

    # Build real Skill Gap Map items from profile skills and missing skills in matches
    skill_gap_map = [
        {"name": s.name, "score": int(s.proficiency)}
        for s in sorted(skills, key=lambda x: x.proficiency, reverse=True)[:4]
    ]
    missing_pool = []
    for m in matches[:3]:
        for ms in (m.missing_skills or []):
            if ms not in missing_pool:
                missing_pool.append(ms)
    for ms in missing_pool:
        if len(skill_gap_map) >= 4:
            break
        if all(item["name"].lower() != ms.lower() for item in skill_gap_map):
            skill_gap_map.append({"name": ms, "score": 35})

    latest_resume_ats = round(float(resumes[0].ats_score), 1) if resumes else None
    mock_avg = round(sum(float(r.score or 0.0) for r in responses) / len(responses), 1) if responses else 0.0

    # Daily AI recommendations based on actual user state
    daily_recommendations = []
    if not resumes:
        daily_recommendations.append({
            "title": "Upload Your PDF Resume",
            "detail": "Run Resume Intelligence to unlock ATS scoring and tailored job keyword matching.",
            "action_url": "/resume",
            "priority": "high",
        })
    if len(skills) < 4:
        daily_recommendations.append({
            "title": "Expand Technical Skills in Profile",
            "detail": "Add at least 5 core skills and 1-2 projects so Job Matching scores reflect your true strengths.",
            "action_url": "/profile",
            "priority": "high",
        })
    if not matches:
        daily_recommendations.append({
            "title": "Discover & Score Opportunities",
            "detail": "Search jobs in Smart Job Search or run the Find Internships autonomous agent workflow.",
            "action_url": "/jobs",
            "priority": "medium",
        })
    if not responses:
        daily_recommendations.append({
            "title": "Complete a Mock Interview Evaluation",
            "detail": "Practice 2 technical and 1 HR question in AI Interview Prep to boost Placement Readiness.",
            "action_url": "/interview",
            "priority": "medium",
        })
    if not daily_recommendations:
        daily_recommendations.append({
            "title": "Review Top Job Skill Gaps",
            "detail": "Open Skill Gap & Roadmap to close remaining missing skills and update your Kanban tracker.",
            "action_url": "/skills",
            "priority": "normal",
        })

    top_matches_preview = []
    for m in matches[:5]:
        j = db.query(Job).filter(Job.id == m.job_id).first()
        if j:
            top_matches_preview.append({
                "job_id": j.id,
                "title": j.title,
                "company": j.company,
                "location": j.location,
                "job_type": j.job_type,
                "compatibility_score": m.compatibility_score,
                "missing_skills": m.missing_skills or [],
            })

    return {
        "user": {"full_name": current_user.full_name, "email": current_user.email},
        "command_center": {
            "target_role": target_role,
            "preferred_locations": preferred_locations,
            "skill_gap_map": skill_gap_map,
            "latest_resume_ats": latest_resume_ats,
            "resumes_count": len(resumes),
            "mock_interviews_completed": len(responses),
            "mock_interview_avg_score": mock_avg,
            "learning_modules_count": len(missing_pool),
        },
        "metrics": {
            "total_jobs_discovered": total_jobs_discovered,
            "recommended_jobs_count": len(recommended_jobs),
            "applications_submitted": len(submitted_apps),
            "applications_total_tracked": len(apps),
            "upcoming_interviews": len(interviews),
            "avg_compatibility_score": avg_compat,
            "skill_development_progress": avg_skill_prof,
            "skills_count": len(skills),
            "unread_notifications": unread_notifs,
        },
        "placement_readiness": readiness,
        "top_matches": top_matches_preview,
        "daily_recommendations": daily_recommendations,
        "recent_activities": [
            {
                "id": log.id,
                "agent_name": log.agent_name,
                "action": log.action,
                "status": log.status,
                "mode": log.mode,
                "duration_ms": log.duration_ms,
                "created_at": log.created_at,
            }
            for log in recent_logs
        ],
        "system_status": {
            "ai_mode": "gemini_ai" if settings.ai_enabled else "deterministic_demo",
            "gemini_configured": settings.ai_enabled,
            "job_providers": job_service.provider_status(),
        },
    }
