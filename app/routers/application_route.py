from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_mysqldb
from app.dependencies import get_current_user
from app.models import User
from app.schemas import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationStage,
    ApplicationStatusUpdate,
)
from app.services import (
    create_application,
    delete_application,
    list_applications,
    update_application_status,
)

router = APIRouter(
    prefix="/applications",
    tags=["Applications"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def add_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Create or retrieve a tracked application for a resume and job posting."""
    try:
        return create_application(current_user.id, payload, db)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/", response_model=list[ApplicationResponse])
def get_my_applications(
    stage: ApplicationStage | None = Query(default=None, description="Optional stage filter"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """List applications for the authenticated user, optionally filtered by stage."""
    return list_applications(current_user.id, db, stage=stage)


@router.patch("/{application_id}", response_model=ApplicationResponse)
def change_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Move an application across funnel stages (saved, applied, interview, offer, rejected)."""
    updated = update_application_status(application_id, current_user.id, payload.status, db)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    return updated


@router.delete("/{application_id}")
def remove_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Delete an application row."""
    deleted = delete_application(application_id, current_user.id, db)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    return {"message": "Application deleted successfully"}
