from datetime import datetime, timezone

from bson import ObjectId
from sqlalchemy.orm import Session

from app.db import mongo_db
from app.models import Application, InterviewSession, JobPosting
from app.rag import evaluate_answer_and_next, generate_opening_question
from app.services.match_service import MONGO_REPORTS_COLLECTION, MONGO_TRACES_COLLECTION

MONGO_TRANSCRIPTS_COLLECTION = "interview_transcripts"


def _build_session_response(session: InterviewSession, transcript_doc: dict) -> dict:
    turns = transcript_doc.get("turns", [])
    current_question = None
    if session.status == "active" and turns and turns[-1].get("user_answer") is None:
        current_question = turns[-1]["question"]

    return {
        "session_id": session.id,
        "application_id": session.application_id,
        "status": session.status,
        "num_questions": transcript_doc.get("num_questions", len(turns)),
        "avg_answer_score": session.avg_answer_score,
        "turns": turns,
        "current_question": current_question,
        "created_at": session.created_at,
    }


def start_interview_session(
    user_id: int,
    application_id: int,
    num_questions: int,
    db: Session,
) -> dict:
    """Start a resume-grounded mock interview session for an application."""
    application = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user_id)
        .first()
    )
    if not application:
        raise LookupError("Application not found")

    job = db.query(JobPosting).filter(JobPosting.id == application.job_id).first()
    job_title = job.title if job else "Software Engineer"
    company = job.company if job else "Target Company"

    missing_skills: list[str] = []
    match_summary = ""
    if application.match_report_mongo_id:
        report = mongo_db[MONGO_REPORTS_COLLECTION].find_one(
            {"_id": ObjectId(application.match_report_mongo_id), "user_id": user_id}
        )
        if report:
            missing_skills = report.get("missing_skills", [])
            match_summary = report.get("summary", "")

    question_out, chunks, trace_data = generate_opening_question(
        user_id=user_id,
        resume_id=application.resume_id,
        job_title=job_title,
        company=company,
        missing_skills=missing_skills,
        match_summary=match_summary,
    )

    now = datetime.now(timezone.utc)
    first_turn = {
        "turn_number": 1,
        "question": question_out.question,
        "focus_area": question_out.focus_area,
        "user_answer": None,
        "score": None,
        "feedback": None,
        "strengths": [],
        "improvements": [],
        "referenced_chunks": chunks,
    }

    transcript_doc = {
        "user_id": user_id,
        "application_id": application.id,
        "resume_id": application.resume_id,
        "job_title": job_title,
        "company": company,
        "missing_skills": missing_skills,
        "num_questions": num_questions,
        "turns": [first_turn],
        "created_at": now,
    }
    inserted = mongo_db[MONGO_TRANSCRIPTS_COLLECTION].insert_one(transcript_doc)
    transcript_id = str(inserted.inserted_id)

    session = InterviewSession(
        user_id=user_id,
        application_id=application.id,
        mongo_transcript_id=transcript_id,
        status="active",
    )
    try:
        db.add(session)
        db.commit()
        db.refresh(session)
    except Exception:
        db.rollback()
        mongo_db[MONGO_TRANSCRIPTS_COLLECTION].delete_one({"_id": inserted.inserted_id})
        raise

    mongo_db[MONGO_TRANSCRIPTS_COLLECTION].update_one(
        {"_id": inserted.inserted_id},
        {"$set": {"session_id": session.id}},
    )
    mongo_db[MONGO_TRACES_COLLECTION].insert_one(
        {
            "user_id": user_id,
            "application_id": application.id,
            "interview_session_id": session.id,
            **trace_data,
            "created_at": now,
        }
    )

    return _build_session_response(session, transcript_doc)


def submit_interview_answer(
    session_id: int,
    user_id: int,
    answer_text: str,
    db: Session,
) -> dict:
    """Evaluate candidate's answer, append feedback in MongoDB, and advance or finish session."""
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user_id)
        .first()
    )
    if not session:
        raise LookupError("Interview session not found")
    if session.status != "active":
        raise ValueError("Interview session is already completed")
    if not session.mongo_transcript_id:
        raise ValueError("Interview transcript missing")

    transcript = mongo_db[MONGO_TRANSCRIPTS_COLLECTION].find_one(
        {"_id": ObjectId(session.mongo_transcript_id), "user_id": user_id}
    )
    if not transcript or not transcript.get("turns"):
        raise ValueError("Interview transcript data not found")

    turns = transcript["turns"]
    current_turn = turns[-1]
    if current_turn.get("user_answer") is not None:
        raise ValueError("No open question awaiting an answer")

    num_questions = int(transcript.get("num_questions", 3))
    is_final_turn = len(turns) >= num_questions
    previous_questions = [t["question"] for t in turns]

    eval_out, chunks, trace_data = evaluate_answer_and_next(
        user_id=user_id,
        resume_id=transcript["resume_id"],
        job_title=transcript["job_title"],
        company=transcript["company"],
        question=current_turn["question"],
        user_answer=answer_text,
        previous_questions=previous_questions,
        missing_skills=transcript.get("missing_skills", []),
        is_final_turn=is_final_turn,
    )

    current_turn["user_answer"] = answer_text
    current_turn["score"] = round(float(eval_out.score), 1)
    current_turn["feedback"] = eval_out.feedback
    current_turn["strengths"] = eval_out.strengths
    current_turn["improvements"] = eval_out.improvements
    current_turn["referenced_chunks"] = chunks

    if is_final_turn:
        scores = [float(t["score"]) for t in turns if t.get("score") is not None]
        avg_score = round(sum(scores) / len(scores), 1) if scores else None
        session.avg_answer_score = avg_score
        session.status = "completed"
        db.commit()
        db.refresh(session)
    else:
        turns.append(
            {
                "turn_number": len(turns) + 1,
                "question": eval_out.next_question,
                "focus_area": "Follow-up & Role Alignment",
                "user_answer": None,
                "score": None,
                "feedback": None,
                "strengths": [],
                "improvements": [],
                "referenced_chunks": [],
            }
        )

    mongo_db[MONGO_TRANSCRIPTS_COLLECTION].update_one(
        {"_id": transcript["_id"]},
        {"$set": {"turns": turns}},
    )
    mongo_db[MONGO_TRACES_COLLECTION].insert_one(
        {
            "user_id": user_id,
            "application_id": session.application_id,
            "interview_session_id": session.id,
            **trace_data,
            "created_at": datetime.now(timezone.utc),
        }
    )

    transcript["turns"] = turns
    return _build_session_response(session, transcript)


def get_interview_session(session_id: int, user_id: int, db: Session) -> dict | None:
    """Return full interview session state and Q&A transcript for session_id."""
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user_id)
        .first()
    )
    if not session or not session.mongo_transcript_id:
        return None

    transcript = mongo_db[MONGO_TRANSCRIPTS_COLLECTION].find_one(
        {"_id": ObjectId(session.mongo_transcript_id), "user_id": user_id}
    )
    if not transcript:
        return None

    return _build_session_response(session, transcript)
