from datetime import datetime, timezone
from uuid import uuid4

from bson import ObjectId
from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue, PointStruct
from sqlalchemy.orm import Session

from app.db import mongo_db, qdrant_client
from app.models import JobPosting
from app.rag import build_jd_chunks, embed_texts, parse_jd_with_llm
from app.schemas import JobCreate

JOB_COLLECTION = "job_chunks"
MONGO_JDS_COLLECTION = "parsed_jds"


def _delete_job_qdrant_points(user_id: int, job_id: int) -> None:
    """Remove all Qdrant points belonging to a specific user's job posting."""
    qdrant_client.delete(
        collection_name=JOB_COLLECTION,
        points_selector=FilterSelector(
            filter=Filter(
                must=[
                    FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                    FieldCondition(key="job_id", match=MatchValue(value=job_id)),
                ]
            )
        ),
    )


def create_job(user_id: int, job_data: JobCreate, db: Session) -> dict:
    """Parse JD via Gemini, store in MongoDB + MySQL, and index chunks into Qdrant."""
    parsed = parse_jd_with_llm(job_data.title, job_data.company, job_data.description)
    chunks = build_jd_chunks(parsed)
    if not chunks:
        raise ValueError("Could not extract any requirements from job description")

    mongo_payload = {
        "user_id": user_id,
        "title": job_data.title,
        "company": job_data.company,
        "raw_description": job_data.description,
        **parsed.model_dump(),
        "created_at": datetime.now(timezone.utc),
    }
    inserted = mongo_db[MONGO_JDS_COLLECTION].insert_one(mongo_payload)
    mongo_id = str(inserted.inserted_id)

    job = JobPosting(
        user_id=user_id,
        title=job_data.title,
        company=job_data.company,
        experience_level=job_data.experience_level,
        mongo_doc_id=mongo_id,
    )

    try:
        db.add(job)
        db.commit()
        db.refresh(job)

        # Backfill job_id into MongoDB document for easier cross-reference
        mongo_db[MONGO_JDS_COLLECTION].update_one(
            {"_id": inserted.inserted_id},
            {"$set": {"job_id": job.id}},
        )

        vectors = embed_texts([c["text"] for c in chunks])
        points = [
            PointStruct(
                id=uuid4().hex,
                vector=vector,
                payload={
                    "user_id": user_id,
                    "job_id": job.id,
                    "requirement_type": chunk["requirement_type"],
                    "text": chunk["text"],
                },
            )
            for chunk, vector in zip(chunks, vectors)
        ]
        qdrant_client.upsert(collection_name=JOB_COLLECTION, points=points)
    except Exception:
        db.rollback()
        mongo_db[MONGO_JDS_COLLECTION].delete_one({"_id": inserted.inserted_id})
        if job.id is not None:
            _delete_job_qdrant_points(user_id, job.id)
            db.query(JobPosting).filter(JobPosting.id == job.id).delete()
            db.commit()
        raise

    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "experience_level": job.experience_level,
        "mongo_doc_id": job.mongo_doc_id,
        "created_at": job.created_at,
        "parsed_data": parsed.model_dump(),
    }


def list_user_jobs(user_id: int, db: Session) -> list[JobPosting]:
    """List all job postings saved by the authenticated user, newest first."""
    return (
        db.query(JobPosting)
        .filter(JobPosting.user_id == user_id)
        .order_by(JobPosting.created_at.desc())
        .all()
    )


def get_job_by_id(job_id: int, user_id: int, db: Session) -> JobPosting | None:
    """Fetch a single job posting owned by the authenticated user."""
    return (
        db.query(JobPosting)
        .filter(JobPosting.id == job_id, JobPosting.user_id == user_id)
        .first()
    )


def get_job_detail(job_id: int, user_id: int, db: Session) -> dict | None:
    """Combine MySQL JobPosting metadata with parsed JD details from MongoDB."""
    job = get_job_by_id(job_id, user_id, db)
    if not job:
        return None

    parsed_data = None
    if job.mongo_doc_id:
        doc = mongo_db[MONGO_JDS_COLLECTION].find_one(
            {"_id": ObjectId(job.mongo_doc_id), "user_id": user_id}
        )
        if doc:
            parsed_data = {
                "must_have_skills": doc.get("must_have_skills", []),
                "nice_to_have_skills": doc.get("nice_to_have_skills", []),
                "responsibilities": doc.get("responsibilities", []),
            }

    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "experience_level": job.experience_level,
        "mongo_doc_id": job.mongo_doc_id,
        "created_at": job.created_at,
        "parsed_data": parsed_data,
    }


def delete_job(job_id: int, user_id: int, db: Session) -> bool:
    """Delete a job posting across Qdrant, MongoDB, and MySQL."""
    job = get_job_by_id(job_id, user_id, db)
    if not job:
        return False

    _delete_job_qdrant_points(user_id, job.id)

    if job.mongo_doc_id:
        mongo_db[MONGO_JDS_COLLECTION].delete_one(
            {"_id": ObjectId(job.mongo_doc_id), "user_id": user_id}
        )

    db.delete(job)
    db.commit()
    return True
