"""Student profile, skills management, and Career Profile Agent endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.base import AgentContext
from app.agents.career_agent import career_profile_agent
from app.database import get_db
from app.models import Skill, StudentProfile, User
from app.schemas import ProfileOut, ProfileUpdate, SkillIn, SkillOut
from app.utils.security import get_current_user


router = APIRouter(prefix="/profile", tags=["Student Profile"])


def _serialize_profile(user: User, profile: StudentProfile) -> ProfileOut:
    return ProfileOut(
        id=profile.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=profile.phone or "",
        college=profile.college or "",
        degree=profile.degree or "",
        branch=profile.branch or "",
        semester=profile.semester or "",
        graduation_year=profile.graduation_year or 2027,
        cgpa=profile.cgpa,
        experience_years=profile.experience_years or 0.0,
        bio=profile.bio or "",
        github_url=profile.github_url or "",
        linkedin_url=profile.linkedin_url or "",
        portfolio_url=profile.portfolio_url or "",
        programming_languages=profile.programming_languages or [],
        soft_skills=profile.soft_skills or [],
        projects=profile.projects or [],
        certifications=profile.certifications or [],
        career_interests=profile.career_interests or [],
        preferred_locations=profile.preferred_locations or [],
        preferred_roles=profile.preferred_roles or [],
        recommended_paths=profile.recommended_paths or [],
        structured_summary=profile.structured_summary or "",
        skills=[SkillOut.model_validate(s) for s in (profile.skills or [])],
    )


def _get_or_create_profile(db: Session, user: User) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    if not profile:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("", response_model=ProfileOut)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _get_or_create_profile(db, current_user)
    return _serialize_profile(current_user, profile)


@router.put("", response_model=ProfileOut)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    data = payload.model_dump(exclude_unset=True)

    if "full_name" in data and data["full_name"]:
        current_user.full_name = data.pop("full_name").strip()
    else:
        data.pop("full_name", None)

    for key, val in data.items():
        setattr(profile, key, val)

    db.commit()
    db.refresh(profile)
    db.refresh(current_user)
    return _serialize_profile(current_user, profile)


@router.post("/skills", response_model=SkillOut)
def add_or_update_skill(
    payload: SkillIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    clean_name = payload.name.strip()
    existing = (
        db.query(Skill)
        .filter(Skill.profile_id == profile.id, Skill.name.ilike(clean_name))
        .first()
    )
    if existing:
        existing.category = payload.category
        existing.proficiency = payload.proficiency
        existing.years_used = payload.years_used
        db.commit()
        db.refresh(existing)
        return existing

    sk = Skill(
        profile_id=profile.id,
        name=clean_name,
        category=payload.category,
        proficiency=payload.proficiency,
        years_used=payload.years_used,
    )
    db.add(sk)
    db.commit()
    db.refresh(sk)
    return sk


@router.delete("/skills/{skill_id}")
def delete_skill(
    skill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    sk = db.query(Skill).filter(Skill.id == skill_id, Skill.profile_id == profile.id).first()
    if not sk:
        raise HTTPException(status_code=404, detail="Skill not found.")
    db.delete(sk)
    db.commit()
    return {"message": "Skill removed."}


@router.post("/analyze")
def analyze_career_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    ctx = AgentContext(db=db, user_id=current_user.id)
    result = career_profile_agent.analyze_profile(ctx, profile)
    return {
        "workflow_id": ctx.workflow_id,
        **result,
    }
