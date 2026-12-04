from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_mysqldb
from app.dependencies import get_current_user
from app.models import User
from app.schemas import JobCreate, JobDetailResponse, JobListItem
from app.services import create_job, delete_job, get_job_detail, list_user_jobs

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=JobDetailResponse, status_code=status.HTTP_201_CREATED)
def add_job(
    job_data: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Submit a job description, extract structured requirements, and index vectors."""
    try:
        return create_job(current_user.id, job_data, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/", response_model=list[JobListItem])
def get_my_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """List all job postings saved by the authenticated user."""
    return list_user_jobs(current_user.id, db)


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_my_job_detail(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Fetch a job posting's MySQL metadata and parsed JD requirements from MongoDB."""
    detail = get_job_detail(job_id, current_user.id, db)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found")
    return detail


@router.delete("/{job_id}")
def remove_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Delete a job posting from MySQL, MongoDB, and Qdrant."""
    deleted = delete_job(job_id, current_user.id, db)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found")
    return {"message": "Job posting deleted successfully"}
