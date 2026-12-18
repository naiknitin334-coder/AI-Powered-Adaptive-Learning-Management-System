"""AI Career Chatbot router powered by Central Agent Orchestrator."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.database import get_db
from app.models import User
from app.schemas import ChatRequest
from app.utils.security import get_current_user


router = APIRouter(prefix="/chatbot", tags=["AI Career Chatbot"])


@router.post("/ask")
def ask_career_chatbot(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return orchestrator.handle_chat(
        db=db,
        user_id=current_user.id,
        message=payload.message,
        job_id=payload.job_id,
        history=payload.history,
    )
