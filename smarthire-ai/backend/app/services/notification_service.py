"""Notification, deadline reminder, calendar ICS export, and confirmation-gated email draft service."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Application, Interview, Notification


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str = "reminder",
    due_at: datetime | None = None,
    action_url: str = "",
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        due_at=due_at,
        action_url=action_url,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


def sync_upcoming_reminders(db: Session, user_id: int) -> List[Notification]:
    """Generate reminder notifications for interviews within 72h and deadlines within 5 days."""
    now = datetime.now(timezone.utc)
    created: List[Notification] = []

    upcoming_interviews = (
        db.query(Interview)
        .filter(
            Interview.user_id == user_id,
            Interview.status == "Scheduled",
            Interview.scheduled_at >= now,
            Interview.scheduled_at <= now + timedelta(days=3),
        )
        .all()
    )
    for iv in upcoming_interviews:
        title = f"Upcoming {iv.interview_type} Interview: {iv.round_name}"
        exists = (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.title == title, Notification.is_read == False)
            .first()
        )
        if not exists:
            created.append(
                create_notification(
                    db,
                    user_id=user_id,
                    title=title,
                    message=f"Scheduled for {iv.scheduled_at.strftime('%Y-%m-%d %H:%M UTC')}. Open AI Interview Prep to practice.",
                    category="interview",
                    due_at=iv.scheduled_at,
                    action_url="/interview",
                )
            )

    upcoming_deadlines = (
        db.query(Application)
        .filter(
            Application.user_id == user_id,
            Application.deadline_date.isnot(None),
            Application.status.in_(["Saved", "Assessment"]),
        )
        .all()
    )
    for app in upcoming_deadlines:
        dl = app.deadline_date
        if dl and dl.tzinfo is None:
            dl = dl.replace(tzinfo=timezone.utc)
        if dl and now <= dl <= now + timedelta(days=5):
            title = f"Application Deadline: {app.company_name}"
            exists = (
                db.query(Notification)
                .filter(Notification.user_id == user_id, Notification.title == title, Notification.is_read == False)
                .first()
            )
            if not exists:
                created.append(
                    create_notification(
                        db,
                        user_id=user_id,
                        title=title,
                        message=f"Role '{app.role_title}' deadline is {dl.strftime('%Y-%m-%d')}.",
                        category="deadline",
                        due_at=dl,
                        action_url="/tracker",
                    )
                )
    return created


def generate_ics_event(title: str, start_dt: datetime, description: str = "", location: str = "") -> str:
    """Create a standard RFC 5545 .ics calendar file string for local or Google Calendar import."""
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(hours=1)
    fmt = "%Y%m%dT%H%M%SZ"
    return "\r\n".join([
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SmartHire AI//Career Calendar//EN",
        "BEGIN:VEVENT",
        f"DTSTART:{start_dt.astimezone(timezone.utc).strftime(fmt)}",
        f"DTEND:{end_dt.astimezone(timezone.utc).strftime(fmt)}",
        f"SUMMARY:{title}",
        f"DESCRIPTION:{description.replace(chr(10), ' ')}",
        f"LOCATION:{location}",
        "END:VEVENT",
        "END:VCALENDAR",
    ])


def prepare_email_draft(
    student_name: str,
    student_email: str,
    company_name: str,
    role_title: str,
    recipient_email: str,
    purpose: str,
) -> Dict[str, Any]:
    """Prepare a structured email draft; requires explicit confirmation before external dispatch."""
    settings = get_settings()
    if purpose == "thank_you":
        subject = f"Thank You - {role_title} Interview | {student_name}"
        body = (
            f"Dear Hiring Team at {company_name},\n\n"
            f"Thank you for taking the time to speak with me regarding the {role_title} position. "
            f"I enjoyed discussing how my background aligns with your engineering team's goals.\n\n"
            f"Please let me know if I can share any additional details.\n\n"
            f"Best regards,\n{student_name}\n{student_email}"
        )
    elif purpose == "application_cover":
        subject = f"Application for {role_title} - {student_name}"
        body = (
            f"Dear {company_name} Recruiting Team,\n\n"
            f"I am writing to express my strong interest in the {role_title} opportunity. "
            f"I have reviewed the role requirements carefully and attached my resume for your consideration.\n\n"
            f"Thank you for your time and consideration.\n\n"
            f"Sincerely,\n{student_name}\n{student_email}"
        )
    else:
        subject = f"Follow-up on {role_title} Application | {student_name}"
        body = (
            f"Dear {company_name} Hiring Team,\n\n"
            f"I hope you are doing well. I wanted to kindly follow up on my application for the {role_title} role "
            f"and reiterate my enthusiasm for contributing to {company_name}.\n\n"
            f"Best regards,\n{student_name}\n{student_email}"
        )

    return {
        "to": recipient_email,
        "subject": subject,
        "body": body,
        "gmail_api_configured": bool(settings.GOOGLE_GMAIL_ENABLED and settings.GOOGLE_CLIENT_ID),
        "delivery_status": "draft_saved_locally_gmail_not_configured"
        if not (settings.GOOGLE_GMAIL_ENABLED and settings.GOOGLE_CLIENT_ID)
        else "ready_for_gmail_dispatch",
    }
