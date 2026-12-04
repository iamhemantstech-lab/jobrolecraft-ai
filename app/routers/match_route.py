from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_mysqldb
from app.dependencies import get_current_user
from app.models import User
from app.schemas import MatchReportResponse, MatchRequest, RagTraceResponse
from app.services import create_or_update_match, get_match_report, get_match_trace

router = APIRouter(
    prefix="/matches",
    tags=["Matching & RAG"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=MatchReportResponse)
def match_resume_to_job(
    payload: MatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Run hybrid RAG matching between a ready resume and a target job posting."""
    try:
        return create_or_update_match(
            user_id=current_user.id,
            resume_id=payload.resume_id,
            job_id=payload.job_id,
            db=db,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/{application_id}", response_model=MatchReportResponse)
def read_match_report(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Retrieve the latest stored hybrid match report for an application."""
    report = get_match_report(application_id, current_user.id, db)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match report not found")
    return report


@router.get("/{application_id}/trace", response_model=RagTraceResponse)
def read_match_trace(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Inspect RAG observability trace (retrieved chunks, cosine scores, latencies)."""
    trace = get_match_trace(application_id, current_user.id, db)
    if not trace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RAG trace not found")
    return trace
