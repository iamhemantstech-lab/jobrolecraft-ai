from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from bson import ObjectId
from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue, PointStruct
from sqlalchemy.orm import Session

from app.db import LocalSession, mongo_db, qdrant_client
from app.models import ResumeMeta
from app.rag import (
    build_resume_chunks,
    embed_texts,
    extract_text_from_file,
    parse_resume_with_llm,
)

RESUME_COLLECTION = "resume_chunks"
MONGO_RESUMES_COLLECTION = "parsed_resumes"


def _delete_resume_qdrant_points(user_id: int, resume_id: int) -> None:
    """Remove all Qdrant points belonging to a specific user's resume."""
    qdrant_client.delete(
        collection_name=RESUME_COLLECTION,
        points_selector=FilterSelector(
            filter=Filter(
                must=[
                    FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                    FieldCondition(key="resume_id", match=MatchValue(value=resume_id)),
                ]
            )
        ),
    )


def create_resume_record(user_id: int, file_name: str, file_path: str, db: Session) -> ResumeMeta:
    """Create initial MySQL resume metadata row with status='processing'."""
    record = ResumeMeta(
        user_id=user_id,
        file_name=file_name,
        file_path=file_path,
        status="processing",
    )
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


def process_resume_background(resume_id: int) -> None:
    """
    Background worker: extract resume text, parse JSON into MongoDB,
    embed chunks into Qdrant, and update MySQL status ('ready' or 'failed').
    """
    db = LocalSession()
    try:
        resume = db.query(ResumeMeta).filter(ResumeMeta.id == resume_id).first()
        if not resume:
            return

        raw_text = extract_text_from_file(resume.file_path)
        parsed = parse_resume_with_llm(raw_text)

        mongo_payload = {
            "user_id": resume.user_id,
            "resume_id": resume.id,
            **parsed.model_dump(),
            "updated_at": datetime.now(timezone.utc),
        }

        collection = mongo_db[MONGO_RESUMES_COLLECTION]
        if resume.mongo_doc_id:
            collection.replace_one(
                {"_id": ObjectId(resume.mongo_doc_id)},
                mongo_payload,
                upsert=True,
            )
            mongo_id = resume.mongo_doc_id
        else:
            inserted = collection.insert_one(mongo_payload)
            mongo_id = str(inserted.inserted_id)

        chunks = build_resume_chunks(parsed)
        if not chunks:
            raise ValueError("No indexable sections found in parsed resume")

        vectors = embed_texts([c["text"] for c in chunks])
        points = [
            PointStruct(
                id=uuid4().hex,
                vector=vector,
                payload={
                    "user_id": resume.user_id,
                    "resume_id": resume.id,
                    "section": chunk["section"],
                    "text": chunk["text"],
                },
            )
            for chunk, vector in zip(chunks, vectors)
        ]

        # Clear stale points before upserting so reprocessing is idempotent
        _delete_resume_qdrant_points(resume.user_id, resume.id)
        qdrant_client.upsert(collection_name=RESUME_COLLECTION, points=points)

        resume.mongo_doc_id = mongo_id
        resume.status = "ready"
        resume.error_message = None
        db.commit()

    except Exception as exc:
        db.rollback()
        resume = db.query(ResumeMeta).filter(ResumeMeta.id == resume_id).first()
        if resume:
            resume.status = "failed"
            resume.error_message = str(exc)[:1000]
            db.commit()
    finally:
        db.close()


def list_user_resumes(user_id: int, db: Session) -> list[ResumeMeta]:
    """Return all resumes belonging to the authenticated user, newest first."""
    return (
        db.query(ResumeMeta)
        .filter(ResumeMeta.user_id == user_id)
        .order_by(ResumeMeta.created_at.desc())
        .all()
    )


def get_resume_by_id(resume_id: int, user_id: int, db: Session) -> ResumeMeta | None:
    """Fetch a single resume owned by the authenticated user."""
    return (
        db.query(ResumeMeta)
        .filter(ResumeMeta.id == resume_id, ResumeMeta.user_id == user_id)
        .first()
    )


def get_resume_detail(resume_id: int, user_id: int, db: Session) -> dict | None:
    """Return MySQL metadata combined with parsed JSON from MongoDB if available."""
    resume = get_resume_by_id(resume_id, user_id, db)
    if not resume:
        return None

    parsed_data = None
    if resume.mongo_doc_id:
        doc = mongo_db[MONGO_RESUMES_COLLECTION].find_one(
            {"_id": ObjectId(resume.mongo_doc_id), "user_id": user_id}
        )
        if doc:
            doc.pop("_id", None)
            doc.pop("user_id", None)
            doc.pop("resume_id", None)
            doc.pop("updated_at", None)
            parsed_data = doc

    return {
        "id": resume.id,
        "file_name": resume.file_name,
        "mongo_doc_id": resume.mongo_doc_id,
        "status": resume.status,
        "error_message": resume.error_message,
        "created_at": resume.created_at,
        "updated_at": resume.updated_at,
        "parsed_data": parsed_data,
    }


def mark_resume_reprocessing(resume: ResumeMeta, db: Session) -> ResumeMeta:
    """Reset status to 'processing' before queuing a retry background job."""
    resume.status = "processing"
    resume.error_message = None
    db.commit()
    db.refresh(resume)
    return resume


def delete_resume(resume_id: int, user_id: int, db: Session) -> bool:
    """Delete a resume across Qdrant, MongoDB, local disk, and MySQL."""
    resume = get_resume_by_id(resume_id, user_id, db)
    if not resume:
        return False

    _delete_resume_qdrant_points(user_id, resume.id)

    if resume.mongo_doc_id:
        mongo_db[MONGO_RESUMES_COLLECTION].delete_one(
            {"_id": ObjectId(resume.mongo_doc_id), "user_id": user_id}
        )

    file_path = Path(resume.file_path)
    if file_path.exists():
        file_path.unlink()

    db.delete(resume)
    db.commit()
    return True
