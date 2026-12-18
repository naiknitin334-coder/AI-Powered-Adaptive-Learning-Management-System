"""Calendar Events, Notifications Center, ICS export, and confirmation-gated Email Drafts."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Application, Interview, Notification, User
from app.schemas import EmailDraftRequest
from app.services.notification_service import (
    generate_ics_event,
    prepare_email_draft,
    sync_upcoming_reminders,
)
from app.utils.security import get_current_user


router = APIRouter(prefix="/notifications", tags=["Calendar & Notifications"])
settings = get_settings()


@router.get("")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_upcoming_reminders(db, current_user.id)
    notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    unread_count = sum(1 for n in notifs if not n.is_read)
    return {"notifications": notifs, "unread_count": unread_count}


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"message": "Marked as read."}


@router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(Notification.user_id == current_user.id).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read."}


@router.get("/calendar")
def get_calendar_events(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.id)
        .order_by(Interview.scheduled_at.asc())
        .all()
    )
    apps_with_deadlines = (
        db.query(Application)
        .filter(Application.user_id == current_user.id, Application.deadline_date.isnot(None))
        .all()
    )

    events = []
    for iv in interviews:
        app_obj = db.query(Application).filter(Application.id == iv.application_id).first()
        events.append({
            "id": f"interview_{iv.id}",
            "raw_id": iv.id,
            "event_type": "interview",
            "title": f"{iv.round_name} — {app_obj.company_name if app_obj else 'Company'}",
            "subtitle": f"{app_obj.role_title if app_obj else ''} ({iv.interview_type})",
            "date": iv.scheduled_at,
            "status": iv.status,
            "meeting_link": iv.meeting_link,
        })
    for a in apps_with_deadlines:
        events.append({
            "id": f"deadline_{a.id}",
            "raw_id": a.id,
            "event_type": "deadline",
            "title": f"Deadline: {a.company_name}",
            "subtitle": f"{a.role_title} ({a.status})",
            "date": a.deadline_date,
            "status": a.status,
            "meeting_link": a.apply_url,
        })

    events.sort(key=lambda x: str(x["date"]))
    return {
        "events": events,
        "google_calendar_configured": bool(settings.GOOGLE_CALENDAR_ENABLED and settings.GOOGLE_CLIENT_ID),
        "google_gmail_configured": bool(settings.GOOGLE_GMAIL_ENABLED and settings.GOOGLE_CLIENT_ID),
    }


@router.get("/calendar/ics/{interview_id}")
def download_interview_ics(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    iv = (
        db.query(Interview)
        .filter(Interview.id == interview_id, Interview.user_id == current_user.id)
        .first()
    )
    if not iv:
        raise HTTPException(status_code=404, detail="Interview not found.")
    app_obj = db.query(Application).filter(Application.id == iv.application_id).first()
    title = f"SmartHire Interview: {iv.round_name} @ {app_obj.company_name if app_obj else ''}"
    ics = generate_ics_event(
        title=title,
        start_dt=iv.scheduled_at,
        description=f"Role: {app_obj.role_title if app_obj else ''}. Notes: {iv.notes}",
        location=iv.meeting_link or "Online",
    )
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="interview_{iv.id}.ics"'},
    )


@router.post("/email-draft")
def create_email_draft(
    payload: EmailDraftRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.confirmed:
        raise HTTPException(
            status_code=409,
            detail="User confirmation is required before preparing or sending an external email draft.",
        )
    app_obj = (
        db.query(Application)
        .filter(Application.id == payload.application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    return prepare_email_draft(
        student_name=current_user.full_name,
        student_email=current_user.email,
        company_name=app_obj.company_name,
        role_title=app_obj.role_title,
        recipient_email=str(payload.recipient_email),
        purpose=payload.purpose,
    )
