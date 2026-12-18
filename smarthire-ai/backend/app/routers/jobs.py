"""Smart Job Search, AI JD Analysis, Compatibility Scoring, and Saved Jobs endpoints."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.base import AgentContext
from app.agents.job_analysis_agent import job_analysis_agent
from app.agents.job_search_agent import job_search_agent
from app.agents.skill_matching_agent import skill_matching_agent
from app.database import get_db
from app.models import Job, JobMatch, StudentProfile, User
from app.schemas import JobCreateManual, JobMatchSummary, JobOut, JobRequirementOut, JobSearchRequest
from app.services.job_service import job_service
from app.utils.security import get_current_user


router = APIRouter(prefix="/jobs", tags=["Jobs & Matching"])


def _to_job_out(job: Job, match: JobMatch | None) -> JobOut:
    return JobOut(
        id=job.id,
        external_id=job.external_id,
        source_provider=job.source_provider,
        title=job.title,
        company=job.company,
        location=job.location,
        is_remote=job.is_remote,
        job_type=job.job_type,
        experience_category=job.experience_category,
        min_experience_years=job.min_experience_years,
        salary_display=job.salary_display,
        apply_url=job.apply_url,
        description=job.description,
        posted_at=job.posted_at,
        ai_summary=job.ai_summary or "",
        requirements=JobRequirementOut.model_validate(job.requirements) if job.requirements else None,
        match=JobMatchSummary(
            compatibility_score=match.compatibility_score,
            skill_score=match.skill_score,
            education_score=match.education_score,
            experience_score=match.experience_score,
            interest_score=match.interest_score,
            location_score=match.location_score,
            matching_skills=match.matching_skills or [],
            partial_skills=match.partial_skills or [],
            missing_skills=match.missing_skills or [],
            explanation=match.explanation or "",
            is_saved=match.is_saved,
        ) if match else None,
    )


@router.get("/providers")
def get_provider_status(current_user: User = Depends(get_current_user)):
    return job_service.provider_status()


@router.post("/search")
def search_jobs(
    payload: JobSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    ctx = AgentContext(db=db, user_id=current_user.id)

    search_res = job_search_agent.search_and_persist(
        ctx,
        query=payload.query,
        location=payload.location,
        company=payload.company,
        job_type=payload.job_type,
        experience_category=payload.experience_category,
        remote_only=payload.remote_only,
        provider=payload.provider,
        limit=payload.limit,
    )

    jobs: List[Job] = search_res["jobs"]
    job_outs: List[JobOut] = []
    for j in jobs:
        match_res = skill_matching_agent.match_job(ctx, profile, j, create_gap_report=False)
        job_outs.append(_to_job_out(j, match_res["match"]))

    job_outs.sort(key=lambda x: x.match.compatibility_score if x.match else 0.0, reverse=True)
    return {
        "workflow_id": ctx.workflow_id,
        "provider_used": search_res["provider_used"],
        "is_demo_catalog": search_res["provider_used"] == "demo_catalog",
        "count": len(job_outs),
        "jobs": job_outs,
    }


@router.get("/recommendations")
def get_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    matches = (
        db.query(JobMatch)
        .filter(JobMatch.user_id == current_user.id)
        .order_by(JobMatch.compatibility_score.desc())
        .limit(15)
        .all()
    )
    if not matches:
        # Run initial discovery automatically so dashboard & recommendations are populated with real scored items
        ctx = AgentContext(db=db, user_id=current_user.id)
        search_res = job_search_agent.search_and_persist(ctx, query="", limit=8)
        for j in search_res["jobs"]:
            skill_matching_agent.match_job(ctx, profile, j, create_gap_report=False)
        matches = (
            db.query(JobMatch)
            .filter(JobMatch.user_id == current_user.id)
            .order_by(JobMatch.compatibility_score.desc())
            .limit(15)
            .all()
        )

    out = []
    for m in matches:
        job = db.query(Job).filter(Job.id == m.job_id).first()
        if job:
            out.append(_to_job_out(job, m))
    return {"jobs": out}


@router.get("/saved")
def list_saved_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    matches = (
        db.query(JobMatch)
        .filter(JobMatch.user_id == current_user.id, JobMatch.is_saved == True)
        .order_by(JobMatch.updated_at.desc())
        .all()
    )
    out = []
    for m in matches:
        job = db.query(Job).filter(Job.id == m.job_id).first()
        if job:
            out.append(_to_job_out(job, m))
    return {"jobs": out}


@router.post("/manual", response_model=JobOut)
def add_custom_job(
    payload: JobCreateManual,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    job = Job(
        source_provider="manual",
        title=payload.title.strip(),
        company=payload.company.strip(),
        location=payload.location.strip(),
        is_remote="remote" in payload.location.lower(),
        job_type=payload.job_type,
        experience_category=payload.experience_category,
        min_experience_years=payload.min_experience_years,
        salary_display=payload.salary_display,
        apply_url=payload.apply_url,
        description=payload.description,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    ctx = AgentContext(db=db, user_id=current_user.id)
    match_res = skill_matching_agent.match_job(ctx, profile, job, create_gap_report=False)
    return _to_job_out(job, match_res["match"])


@router.get("/{job_id}", response_model=JobOut)
def get_job_detail(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    match = (
        db.query(JobMatch)
        .filter(JobMatch.user_id == current_user.id, JobMatch.job_id == job.id)
        .first()
    )
    return _to_job_out(job, match)


@router.post("/{job_id}/analyze", response_model=JobOut)
def analyze_job_description(
    job_id: int,
    force_refresh: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    ctx = AgentContext(db=db, user_id=current_user.id)
    job_analysis_agent.analyze_job(ctx, job, force_refresh=force_refresh)
    match_res = skill_matching_agent.match_job(ctx, profile, job, create_gap_report=False)
    db.refresh(job)
    return _to_job_out(job, match_res["match"])


@router.post("/{job_id}/save")
def toggle_save_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    match = (
        db.query(JobMatch)
        .filter(JobMatch.user_id == current_user.id, JobMatch.job_id == job.id)
        .first()
    )
    if not match:
        ctx = AgentContext(db=db, user_id=current_user.id)
        match = skill_matching_agent.match_job(ctx, profile, job, create_gap_report=False)["match"]

    match.is_saved = not match.is_saved
    db.commit()
    return {"job_id": job.id, "is_saved": match.is_saved}
