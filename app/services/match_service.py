from datetime import datetime, timezone

from bson import ObjectId
from sqlalchemy.orm import Session

from app.db import mongo_db
from app.models import Application
from app.rag import run_hybrid_match
from app.services.job_service import MONGO_JDS_COLLECTION, get_job_by_id
from app.services.resume_service import MONGO_RESUMES_COLLECTION, get_resume_by_id

MONGO_REPORTS_COLLECTION = "match_reports"
MONGO_TRACES_COLLECTION = "rag_traces"


def create_or_update_match(user_id: int, resume_id: int, job_id: int, db: Session) -> dict:
    """
    Run hybrid RAG match between a ready resume and job posting,
    persist report + rag_trace in MongoDB, and upsert Application in MySQL.
    """
    resume = get_resume_by_id(resume_id, user_id, db)
    if not resume:
        raise LookupError("Resume not found")
    if resume.status != "ready" or not resume.mongo_doc_id:
        raise ValueError(f"Resume is not ready for matching (current status: {resume.status})")

    job = get_job_by_id(job_id, user_id, db)
    if not job:
        raise LookupError("Job posting not found")
    if not job.mongo_doc_id:
        raise ValueError("Job description is missing parsed data")

    parsed_resume = mongo_db[MONGO_RESUMES_COLLECTION].find_one(
        {"_id": ObjectId(resume.mongo_doc_id), "user_id": user_id}
    )
    parsed_jd = mongo_db[MONGO_JDS_COLLECTION].find_one(
        {"_id": ObjectId(job.mongo_doc_id), "user_id": user_id}
    )
    if not parsed_resume or not parsed_jd:
        raise ValueError("Parsed resume or job document missing in MongoDB")

    report_data, trace_data = run_hybrid_match(
        user_id=user_id,
        resume_id=resume_id,
        parsed_resume=parsed_resume,
        parsed_jd=parsed_jd,
    )

    now = datetime.now(timezone.utc)
    report_doc = {
        "user_id": user_id,
        "resume_id": resume_id,
        "job_id": job_id,
        **report_data,
        "created_at": now,
    }
    report_insert = mongo_db[MONGO_REPORTS_COLLECTION].insert_one(report_doc)
    report_mongo_id = str(report_insert.inserted_id)

    application = (
        db.query(Application)
        .filter(
            Application.user_id == user_id,
            Application.job_id == job_id,
            Application.resume_id == resume_id,
        )
        .first()
    )

    try:
        if application:
            application.match_score = report_data["overall_score"]
            application.match_report_mongo_id = report_mongo_id
        else:
            application = Application(
                user_id=user_id,
                job_id=job_id,
                resume_id=resume_id,
                status="saved",
                match_score=report_data["overall_score"],
                match_report_mongo_id=report_mongo_id,
            )
            db.add(application)
        db.commit()
        db.refresh(application)
    except Exception:
        db.rollback()
        mongo_db[MONGO_REPORTS_COLLECTION].delete_one({"_id": report_insert.inserted_id})
        raise

    trace_doc = {
        "user_id": user_id,
        "application_id": application.id,
        "match_report_mongo_id": report_mongo_id,
        **trace_data,
        "created_at": now,
    }
    trace_insert = mongo_db[MONGO_TRACES_COLLECTION].insert_one(trace_doc)
    trace_id = str(trace_insert.inserted_id)

    mongo_db[MONGO_REPORTS_COLLECTION].update_one(
        {"_id": report_insert.inserted_id},
        {"$set": {"application_id": application.id, "trace_id": trace_id}},
    )

    return {
        "application_id": application.id,
        "resume_id": resume_id,
        "job_id": job_id,
        **report_data,
        "trace_id": trace_id,
    }


def get_match_report(application_id: int, user_id: int, db: Session) -> dict | None:
    """Fetch stored match report for an application owned by user_id."""
    application = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user_id)
        .first()
    )
    if not application or not application.match_report_mongo_id:
        return None

    doc = mongo_db[MONGO_REPORTS_COLLECTION].find_one(
        {"_id": ObjectId(application.match_report_mongo_id), "user_id": user_id}
    )
    if not doc:
        return None

    return {
        "application_id": application.id,
        "resume_id": application.resume_id,
        "job_id": application.job_id,
        "overall_score": doc["overall_score"],
        "keyword_score": doc["keyword_score"],
        "semantic_score": doc["semantic_score"],
        "matched_skills": doc.get("matched_skills", []),
        "summary": doc["summary"],
        "matched_items": doc.get("matched_items", []),
        "missing_skills": doc.get("missing_skills", []),
        "bullet_rewrites": doc.get("bullet_rewrites", []),
        "trace_id": doc.get("trace_id"),
    }


def get_match_trace(application_id: int, user_id: int, db: Session) -> dict | None:
    """Fetch RAG observability trace (chunks, scores, latencies) for an application."""
    application = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user_id)
        .first()
    )
    if not application:
        return None

    doc = mongo_db[MONGO_TRACES_COLLECTION].find_one(
        {"application_id": application.id, "user_id": user_id},
        sort=[("created_at", -1)],
    )
    if not doc:
        return None

    return {
        "id": str(doc["_id"]),
        "user_id": doc["user_id"],
        "pipeline_type": doc["pipeline_type"],
        "application_id": doc.get("application_id"),
        "model_name": doc["model_name"],
        "latency_ms": doc["latency_ms"],
        "retrieved_chunks": doc.get("retrieved_chunks", []),
        "created_at": doc["created_at"],
    }
