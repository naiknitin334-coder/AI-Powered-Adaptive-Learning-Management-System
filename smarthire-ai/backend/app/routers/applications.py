"""Application Tracker (Kanban), Interview Scheduling, and Progress Reports router."""
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.application_agent import application_management_agent
from app.agents.base import AgentContext
from app.database import get_db
from app.models import Application, Interview, User
from app.schemas import ApplicationCreate, ApplicationUpdate, ScheduleInterviewCreate
from app.services.notification_service import create_notification, sync_upcoming_reminders
from app.utils.security import get_current_user


router = APIRouter(prefix="/applications", tags=["Application Tracker"])


@router.get("")
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apps = (
        db.query(Application)
        .filter(Application.user_id == current_user.id)
        .order_by(Application.updated_at.desc())
        .all()
    )
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.id)
        .order_by(Interview.scheduled_at.asc())
        .all()
    )
    iv_by_app = {}
    for iv in interviews:
        iv_by_app.setdefault(iv.application_id, []).append(iv)

    return {
        "applications": [
            {
                "id": a.id,
                "job_id": a.job_id,
                "company_name": a.company_name,
                "role_title": a.role_title,
                "location": a.location,
                "apply_url": a.apply_url,
                "status": a.status,
                "applied_date": a.applied_date,
                "deadline_date": a.deadline_date,
                "compatibility_score": a.compatibility_score,
                "notes": a.notes,
                "created_at": a.created_at,
                "updated_at": a.updated_at,
                "interviews": iv_by_app.get(a.id, []),
            }
            for a in apps
        ]
    }


@router.post("", status_code=201)
def create_application(
    payload: ApplicationCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.status == "Applied" and not payload.confirmed:
        raise HTTPException(
            status_code=409,
            detail="Confirmation required before recording an external application submission.",
        )

    app_obj = Application(
        user_id=current_user.id,
        job_id=payload.job_id,
        company_name=payload.company_name.strip(),
        role_title=payload.role_title.strip(),
        location=payload.location.strip(),
        apply_url=payload.apply_url.strip(),
        status=payload.status,
        applied_date=datetime.now(timezone.utc) if payload.status == "Applied" else None,
        deadline_date=payload.deadline_date,
        compatibility_score=payload.compatibility_score,
        notes=payload.notes,
    )
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)

    background_tasks.add_task(sync_upcoming_reminders, db, current_user.id)
    return app_obj


@router.patch("/{application_id}")
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_obj = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    if payload.status is not None:
        if payload.status == "Applied" and app_obj.status == "Saved" and not payload.confirmed:
            raise HTTPException(
                status_code=409,
                detail="Please confirm that you have submitted this application externally.",
            )
        app_obj.status = payload.status
        if payload.status == "Applied" and not app_obj.applied_date:
            app_obj.applied_date = datetime.now(timezone.utc)
    if payload.deadline_date is not None:
        app_obj.deadline_date = payload.deadline_date
    if payload.notes is not None:
        app_obj.notes = payload.notes
    if payload.location is not None:
        app_obj.location = payload.location

    db.commit()
    db.refresh(app_obj)
    return app_obj


@router.delete("/{application_id}")
def delete_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_obj = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app_obj)
    db.commit()
    return {"message": "Application deleted."}


@router.post("/interviews", status_code=201)
def schedule_interview(
    payload: ScheduleInterviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_obj = (
        db.query(Application)
        .filter(Application.id == payload.application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    iv = Interview(
        application_id=app_obj.id,
        user_id=current_user.id,
        round_name=payload.round_name,
        interview_type=payload.interview_type,
        scheduled_at=payload.scheduled_at,
        meeting_link=payload.meeting_link,
        notes=payload.notes,
    )
    if app_obj.status in ("Saved", "Applied", "Assessment"):
        app_obj.status = "Interview"

    db.add(iv)
    db.commit()
    db.refresh(iv)

    create_notification(
        db,
        user_id=current_user.id,
        title=f"Interview Scheduled: {app_obj.company_name}",
        message=f"{payload.round_name} ({payload.interview_type}) on {payload.scheduled_at.strftime('%Y-%m-%d %H:%M')}.",
        category="interview",
        due_at=payload.scheduled_at,
        action_url="/calendar",
    )
    return iv


@router.get("/report")
def application_progress_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ctx = AgentContext(db=db, user_id=current_user.id)
    return application_management_agent.generate_progress_report(ctx)
