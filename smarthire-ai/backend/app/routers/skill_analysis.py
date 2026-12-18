"""Skill Gap Analysis, Learning Resource Progress, and 30/60/90-day Career Roadmap router."""
import copy
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.agents.base import AgentContext
from app.agents.career_advisor_agent import career_advisor_agent
from app.agents.skill_matching_agent import skill_matching_agent
from app.database import get_db
from app.models import CareerRoadmap, Job, SkillGapReport, StudentProfile, User
from app.schemas import ResourceToggleRequest, RoadmapRequest, SkillGapRequest
from app.services.matching_service import (
    collect_student_skills,
    get_learning_resources_for_skills,
)
from app.utils.security import get_current_user


router = APIRouter(prefix="/skill-analysis", tags=["Skill Gap & Career Roadmap"])


@router.post("/gap-report")
def generate_skill_gap_report(
    payload: SkillGapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    ctx = AgentContext(db=db, user_id=current_user.id)

    if payload.job_id:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found.")
        res = skill_matching_agent.match_job(ctx, profile, job, create_gap_report=True)
        return {"report": res["gap_report"], "match": res["match"], "mode": res["mode"]}

    # Role-based gap report when no specific job_id is given
    target_role = payload.target_role.strip() or (profile.preferred_roles[0] if profile and profile.preferred_roles else "AI / Full-Stack Engineer")
    role_benchmarks = {
        "ai": ["Python", "Machine Learning", "PyTorch", "NLP", "Generative AI", "SQL", "FastAPI", "Git"],
        "data": ["Python", "SQL", "Data Analysis", "Machine Learning", "AWS", "Git", "Communication"],
        "full": ["React", "JavaScript", "TypeScript", "Python", "FastAPI", "SQL", "HTML/CSS", "Git", "Docker"],
        "backend": ["Python", "FastAPI", "SQL", "Data Structures & Algorithms", "Docker", "Git", "Linux"],
        "frontend": ["React", "JavaScript", "TypeScript", "HTML/CSS", "Git", "Communication"],
    }
    rl = target_role.lower()
    benchmark = role_benchmarks["full"]
    for key, skills in role_benchmarks.items():
        if key in rl:
            benchmark = skills
            break

    student_skills = collect_student_skills(profile)
    matching = [s for s in benchmark if s.lower() in student_skills]
    missing = [s for s in benchmark if s.lower() not in student_skills]
    compat = round((len(matching) / len(benchmark) * 100.0), 1) if benchmark else 60.0

    priorities = [
        {
            "skill": sk,
            "priority": "High" if idx < 3 else "Medium",
            "reason": f"Core competency expected for {target_role} roles",
            "estimated_hours": 12 if idx < 3 else 8,
            "completed": False,
        }
        for idx, sk in enumerate(missing)
    ]
    resources = get_learning_resources_for_skills(missing)
    report = SkillGapReport(
        user_id=current_user.id,
        target_role=target_role,
        compatibility_percentage=compat,
        matching_skills=matching,
        partial_skills=[],
        missing_skills=missing,
        learning_priorities=priorities,
        recommended_resources=resources,
        summary=f"Matched {len(matching)} of {len(benchmark)} benchmark skills for {target_role}.",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"report": report, "mode": "deterministic_demo"}


@router.get("/reports")
def list_gap_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reports = (
        db.query(SkillGapReport)
        .filter(SkillGapReport.user_id == current_user.id)
        .order_by(SkillGapReport.created_at.desc())
        .limit(15)
        .all()
    )
    return {"reports": reports}


@router.post("/resource-progress")
def toggle_resource_progress(
    payload: ResourceToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(SkillGapReport)
        .filter(SkillGapReport.id == payload.report_id, SkillGapReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Skill gap report not found.")
    resources = copy.deepcopy(report.recommended_resources or [])
    if payload.resource_index < 0 or payload.resource_index >= len(resources):
        raise HTTPException(status_code=400, detail="Invalid resource index.")
    resources[payload.resource_index]["completed"] = payload.completed
    report.recommended_resources = resources
    flag_modified(report, "recommended_resources")
    db.commit()
    db.refresh(report)
    return {"report": report}


@router.post("/roadmap")
def generate_career_roadmap(
    payload: RoadmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    ctx = AgentContext(db=db, user_id=current_user.id)
    res = career_advisor_agent.build_roadmap_and_readiness(
        ctx, profile, target_role=payload.target_role, horizon_days=payload.horizon_days
    )
    return {
        "workflow_id": ctx.workflow_id,
        "roadmap": res["roadmap"],
        "readiness": res["readiness"],
        "mode": res["mode"],
    }


@router.get("/roadmaps")
def list_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roadmaps = (
        db.query(CareerRoadmap)
        .filter(CareerRoadmap.user_id == current_user.id)
        .order_by(CareerRoadmap.created_at.desc())
        .limit(10)
        .all()
    )
    return {"roadmaps": roadmaps}
