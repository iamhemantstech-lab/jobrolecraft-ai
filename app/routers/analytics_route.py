from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_mysqldb
from app.dependencies import get_current_user
from app.models import User
from app.schemas import AnalyticsSummaryResponse
from app.services import get_analytics_summary

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def read_analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_mysqldb),
):
    """Return SQL-aggregated job hunt funnel stats, conversion rate, and company breakdown."""
    return get_analytics_summary(current_user.id, db)
