from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import BASE_DIR
from app.db import get_mysqldb
from app.dependencies import get_current_user
from app.models import User
from app.schemas import ResumeDetailResponse, ResumeListItem, ResumeUploadResponse
from app.services import (
    create_resume_record,
    delete_resume,
    get_resume_by_id,
    get_resume_detail,
    list_user_resumes,
    mark_resume_reprocessing,
    process_resume_background,
)

ALLOWED_EXTENSIONS = {".pdf", ".txt"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
UPLOADS_DIR = BASE_DIR / "uploads"

router = APIRouter(
    prefix="/resumes",
    tags=["Resumes"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Accept a PDF/TXT resume upload and schedule async parsing + vector indexing."""
    safe_name = Path(file.filename or "resume").name
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf and .txt resume files are supported",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume file exceeds 5 MB limit",
        )

    user_dir = UPLOADS_DIR / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_path = user_dir / f"{uuid4().hex}_{safe_name}"
    stored_path.write_bytes(content)

    record = create_resume_record(
        user_id=current_user.id,
        file_name=safe_name,
        file_path=str(stored_path),
        db=db,
    )
    background_tasks.add_task(process_resume_background, record.id)

    return {
        "id": record.id,
        "file_name": record.file_name,
        "status": record.status,
        "message": "Resume upload accepted and queued for background processing",
    }


@router.get("/", response_model=list[ResumeListItem])
def get_my_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """List all resumes uploaded by the authenticated user."""
    return list_user_resumes(current_user.id, db)


@router.get("/{resume_id}", response_model=ResumeDetailResponse)
def get_my_resume_detail(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Fetch resume status (MySQL) and parsed JSON sections (MongoDB)."""
    detail = get_resume_detail(resume_id, current_user.id, db)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found",
        )
    return detail


@router.post(
    "/{resume_id}/reprocess",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def reprocess_resume(
    resume_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Retry background parsing and Qdrant indexing for an uploaded resume."""
    resume = get_resume_by_id(resume_id, current_user.id, db)
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found",
        )

    mark_resume_reprocessing(resume, db)
    background_tasks.add_task(process_resume_background, resume.id)

    return {
        "id": resume.id,
        "file_name": resume.file_name,
        "status": resume.status,
        "message": "Resume queued for reprocessing",
    }


@router.delete("/{resume_id}")
def remove_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Delete a resume from MySQL, MongoDB, Qdrant, and local storage."""
    deleted = delete_resume(resume_id, current_user.id, db)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found",
        )
    return {"message": "Resume deleted successfully"}
