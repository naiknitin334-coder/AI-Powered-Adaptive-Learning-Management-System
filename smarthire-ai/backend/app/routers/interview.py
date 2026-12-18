"""AI Interview Preparation & Mock Interview Evaluation router."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.base import AgentContext
from app.agents.interview_agent import interview_prep_agent
from app.database import get_db
from app.models import InterviewQuestion, InterviewResponse, Job, User
from app.schemas import InterviewEvaluateRequest, InterviewGenerateRequest
from app.utils.security import get_current_user


router = APIRouter(prefix="/interview", tags=["AI Interview Prep"])


@router.post("/generate")
def generate_interview_questions(
    payload: InterviewGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == payload.job_id).first() if payload.job_id else None
    if payload.job_id and not job:
        raise HTTPException(status_code=404, detail="Selected job not found.")

    ctx = AgentContext(db=db, user_id=current_user.id)
    res = interview_prep_agent.generate_questions(
        ctx,
        role_title=payload.role_title,
        job=job,
        question_type=payload.question_type,
        difficulty=payload.difficulty,
        count=payload.count,
    )
    return {
        "workflow_id": ctx.workflow_id,
        "mode": res["mode"],
        "questions": res["questions"],
    }


@router.get("/questions")
def list_interview_questions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    questions = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.user_id == current_user.id)
        .order_by(InterviewQuestion.created_at.desc())
        .limit(40)
        .all()
    )
    responses = (
        db.query(InterviewResponse)
        .filter(InterviewResponse.user_id == current_user.id)
        .order_by(InterviewResponse.evaluated_at.desc())
        .all()
    )
    latest_by_q = {}
    for r in responses:
        if r.question_id not in latest_by_q:
            latest_by_q[r.question_id] = r

    avg_score = round(sum(r.score for r in responses) / len(responses), 1) if responses else 0.0
    weak_pool = []
    for r in responses[:10]:
        weak_pool.extend(r.weak_areas or [])

    return {
        "questions": [
            {
                "id": q.id,
                "job_id": q.job_id,
                "role_title": q.role_title,
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "topic": q.topic,
                "question_text": q.question_text,
                "model_answer": q.model_answer,
                "explanation": q.explanation,
                "expected_keywords": q.expected_keywords,
                "latest_evaluation": latest_by_q.get(q.id),
            }
            for q in questions
        ],
        "stats": {
            "total_answered": len(responses),
            "average_score": avg_score,
            "common_weak_areas": list(dict.fromkeys(weak_pool))[:5],
        },
    }


@router.post("/evaluate")
def evaluate_mock_answer(
    payload: InterviewEvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.id == payload.question_id, InterviewQuestion.user_id == current_user.id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=404, detail="Interview question not found.")

    ctx = AgentContext(db=db, user_id=current_user.id)
    res = interview_prep_agent.evaluate_answer(ctx, question, payload.user_answer)
    return {
        "workflow_id": ctx.workflow_id,
        "evaluation": res["evaluation"],
        "model_answer": question.model_answer,
        "explanation": question.explanation,
        "mode": res["mode"],
    }
