from datetime import datetime
from typing import Literal

from pydantic import BaseModel

ApplicationStage = Literal["saved", "applied", "interview", "offer", "rejected"]


class ApplicationCreate(BaseModel):
    resume_id: int
    job_id: int
    status: ApplicationStage = "saved"


class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStage


class ApplicationResponse(BaseModel):
    id: int
    job_id: int
    resume_id: int
    job_title: str
    company: str
    resume_file_name: str
    status: str
    match_score: float | None = None
    match_report_mongo_id: str | None = None
    created_at: datetime
    updated_at: datetime


class CompanyBreakdownItem(BaseModel):
    company: str
    applications_count: int
    avg_match_score: float | None = None


class AnalyticsSummaryResponse(BaseModel):
    total_applications: int
    stage_counts: dict[str, int]
    avg_match_score: float | None = None
    interview_conversion_rate_pct: float
    total_interview_sessions: int
    avg_interview_score: float | None = None
    by_company: list[CompanyBreakdownItem]
