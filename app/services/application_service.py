from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Application, InterviewSession, JobPosting, ResumeMeta
from app.schemas import ApplicationCreate, ApplicationStage
from app.services.job_service import get_job_by_id
from app.services.resume_service import get_resume_by_id


def _format_application_row(
    app_row: Application, job_title: str, company: str, resume_file_name: str
) -> dict:
    return {
        "id": app_row.id,
        "job_id": app_row.job_id,
        "resume_id": app_row.resume_id,
        "job_title": job_title,
        "company": company,
        "resume_file_name": resume_file_name,
        "status": app_row.status,
        "match_score": app_row.match_score,
        "match_report_mongo_id": app_row.match_report_mongo_id,
        "created_at": app_row.created_at,
        "updated_at": app_row.updated_at,
    }


def _fetch_enriched_application(application_id: int, user_id: int, db: Session) -> dict | None:
    row = db.execute(
        select(Application, JobPosting.title, JobPosting.company, ResumeMeta.file_name)
        .join(JobPosting, Application.job_id == JobPosting.id)
        .join(ResumeMeta, Application.resume_id == ResumeMeta.id)
        .where(Application.id == application_id, Application.user_id == user_id)
    ).first()
    if not row:
        return None
    return _format_application_row(*row)


def create_application(user_id: int, payload: ApplicationCreate, db: Session) -> dict:
    """Create a tracked job application (or return existing one for the same job+resume)."""
    resume = get_resume_by_id(payload.resume_id, user_id, db)
    if not resume:
        raise LookupError("Resume not found")

    job = get_job_by_id(payload.job_id, user_id, db)
    if not job:
        raise LookupError("Job posting not found")

    existing = (
        db.query(Application)
        .filter(
            Application.user_id == user_id,
            Application.job_id == payload.job_id,
            Application.resume_id == payload.resume_id,
        )
        .first()
    )
    if existing:
        return _format_application_row(existing, job.title, job.company, resume.file_name)

    record = Application(
        user_id=user_id,
        job_id=payload.job_id,
        resume_id=payload.resume_id,
        status=payload.status,
    )
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise

    return _format_application_row(record, job.title, job.company, resume.file_name)


def list_applications(
    user_id: int,
    db: Session,
    stage: ApplicationStage | None = None,
) -> list[dict]:
    """List tracked applications enriched with job and resume metadata via SQL JOIN."""
    stmt = (
        select(Application, JobPosting.title, JobPosting.company, ResumeMeta.file_name)
        .join(JobPosting, Application.job_id == JobPosting.id)
        .join(ResumeMeta, Application.resume_id == ResumeMeta.id)
        .where(Application.user_id == user_id)
    )
    if stage:
        stmt = stmt.where(Application.status == stage)

    rows = db.execute(stmt.order_by(Application.updated_at.desc())).all()
    return [_format_application_row(*row) for row in rows]


def update_application_status(
    application_id: int,
    user_id: int,
    new_status: ApplicationStage,
    db: Session,
) -> dict | None:
    """Update the pipeline stage of an application owned by user_id."""
    app_row = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user_id)
        .first()
    )
    if not app_row:
        return None

    app_row.status = new_status
    db.commit()
    return _fetch_enriched_application(application_id, user_id, db)


def delete_application(application_id: int, user_id: int, db: Session) -> bool:
    """Delete an application row (CASCADE cleans up child interview_sessions)."""
    app_row = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user_id)
        .first()
    )
    if not app_row:
        return False

    db.delete(app_row)
    db.commit()
    return True


def get_analytics_summary(user_id: int, db: Session) -> dict:
    """Compute job-hunt funnel counts, conversion rate, and company breakdown using SQL."""
    stages = ("saved", "applied", "interview", "offer", "rejected")
    agg_row = db.execute(
        select(
            func.count(Application.id).label("total"),
            func.avg(Application.match_score).label("avg_match"),
            *[
                func.coalesce(
                    func.sum(case((Application.status == st, 1), else_=0)), 0
                ).label(st)
                for st in stages
            ],
        ).where(Application.user_id == user_id)
    ).one()

    total_applications = int(agg_row.total or 0)
    stage_counts = {st: int(getattr(agg_row, st) or 0) for st in stages}
    avg_match_score = round(float(agg_row.avg_match), 1) if agg_row.avg_match is not None else None

    submitted_total = (
        stage_counts["applied"]
        + stage_counts["interview"]
        + stage_counts["offer"]
        + stage_counts["rejected"]
    )
    progressed = stage_counts["interview"] + stage_counts["offer"]
    conversion_rate = round((progressed / submitted_total) * 100.0, 1) if submitted_total else 0.0

    interview_row = db.execute(
        select(
            func.count(InterviewSession.id).label("total_sessions"),
            func.avg(InterviewSession.avg_answer_score).label("avg_score"),
        ).where(InterviewSession.user_id == user_id)
    ).one()

    company_rows = db.execute(
        select(
            JobPosting.company,
            func.count(Application.id).label("apps_count"),
            func.avg(Application.match_score).label("avg_score"),
        )
        .join(JobPosting, Application.job_id == JobPosting.id)
        .where(Application.user_id == user_id)
        .group_by(JobPosting.company)
        .order_by(func.count(Application.id).desc())
    ).all()

    by_company = [
        {
            "company": row.company,
            "applications_count": int(row.apps_count),
            "avg_match_score": round(float(row.avg_score), 1) if row.avg_score is not None else None,
        }
        for row in company_rows
    ]

    return {
        "total_applications": total_applications,
        "stage_counts": stage_counts,
        "avg_match_score": avg_match_score,
        "interview_conversion_rate_pct": conversion_rate,
        "total_interview_sessions": int(interview_row.total_sessions or 0),
        "avg_interview_score": (
            round(float(interview_row.avg_score), 1)
            if interview_row.avg_score is not None
            else None
        ),
        "by_company": by_company,
    }
