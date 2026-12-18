"""Resume Intelligence router: PDF upload, real extraction, ATS audit, tailoring & PDF download."""
from pathlib import Path
from typing import List
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.agents.base import AgentContext
from app.agents.resume_agent import resume_intelligence_agent
from app.config import get_settings
from app.database import get_db
from app.models import Job, Resume, Skill, StudentProfile, User
from app.schemas import ResumeOut, ResumeTailorRequest
from app.services.resume_service import render_markdown_to_pdf_bytes
from app.utils.pdf_utils import validate_and_extract_pdf
from app.utils.security import get_current_user


router = APIRouter(prefix="/resume", tags=["Resume Intelligence"])
settings = get_settings()


@router.post("/upload", response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_bytes = await file.read()
    try:
        extracted_text, page_count = validate_and_extract_pdf(
            raw_bytes, file.filename or "", max_size_mb=settings.MAX_UPLOAD_SIZE_MB
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    user_dir = settings.UPLOAD_DIR / f"user_{current_user.id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:12]}_{Path(file.filename or 'resume.pdf').name}"
    stored_path = user_dir / safe_name
    stored_path.write_bytes(raw_bytes)

    # Mark previous resumes as non-primary
    db.query(Resume).filter(Resume.user_id == current_user.id).update({"is_primary": False})

    resume = Resume(
        user_id=current_user.id,
        filename=Path(file.filename or "resume.pdf").name,
        stored_path=str(stored_path),
        file_size_bytes=len(raw_bytes),
        extracted_text=extracted_text,
        parsed_data={"page_count": page_count},
        is_primary=True,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    ctx = AgentContext(db=db, user_id=current_user.id)
    resume_intelligence_agent.analyze_resume(ctx, resume)

    # Sync newly discovered resume skills into StudentProfile skills if not already present
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if profile:
        found_skills = (resume.parsed_data or {}).get("skills_found") or []
        for sk_name in found_skills:
            exists = (
                db.query(Skill)
                .filter(Skill.profile_id == profile.id, Skill.name.ilike(sk_name))
                .first()
            )
            if not exists:
                db.add(
                    Skill(
                        profile_id=profile.id,
                        name=sk_name,
                        category="technical",
                        proficiency=70,
                        verified_from_resume=True,
                    )
                )
        db.commit()

    db.refresh(resume)
    return resume


@router.get("", response_model=List[ResumeOut])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )


@router.post("/tailor")
def tailor_resume(
    payload: ResumeTailorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Target job not found.")

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    ctx = AgentContext(db=db, user_id=current_user.id)
    return resume_intelligence_agent.tailor_for_job(ctx, resume, profile, job)


@router.post("/tailor/download-pdf")
def download_tailored_resume_pdf(
    payload: ResumeTailorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Target job not found.")

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    ctx = AgentContext(db=db, user_id=current_user.id)
    tailored = resume_intelligence_agent.tailor_for_job(ctx, resume, profile, job)
    pdf_bytes = render_markdown_to_pdf_bytes(
        f"{current_user.full_name} - {job.title}", tailored["tailored_markdown"]
    )
    safe_role = "".join(c if c.isalnum() else "_" for c in job.title)[:40]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="SmartHire_Tailored_{safe_role}.pdf"'},
    )


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    try:
        p = Path(resume.stored_path)
        if p.exists():
            p.unlink()
    except Exception:
        pass
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted."}
