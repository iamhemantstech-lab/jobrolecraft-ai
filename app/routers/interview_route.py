from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_mysqldb
from app.dependencies import get_current_user
from app.models import User
from app.schemas import (
    InterviewAnswerRequest,
    InterviewSessionResponse,
    InterviewStartRequest,
)
from app.services import (
    get_interview_session,
    start_interview_session,
    submit_interview_answer,
)

router = APIRouter(
    prefix="/interviews",
    tags=["Mock Interviews"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/start", response_model=InterviewSessionResponse, status_code=status.HTTP_201_CREATED)
def start_interview(
    payload: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Start a resume-grounded mock interview session for an application."""
    try:
        return start_interview_session(
            user_id=current_user.id,
            application_id=payload.application_id,
            num_questions=payload.num_questions,
            db=db,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/{session_id}/answer", response_model=InterviewSessionResponse)
def submit_answer(
    session_id: int,
    payload: InterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Submit an answer, receive AI score + feedback, and get the next question."""
    try:
        return submit_interview_answer(
            session_id=session_id,
            user_id=current_user.id,
            answer_text=payload.answer,
            db=db,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/{session_id}", response_model=InterviewSessionResponse)
def read_interview_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Fetch a mock interview session and its full Q&A transcript."""
    result = get_interview_session(session_id, current_user.id, db)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview session not found",
        )
    return result
