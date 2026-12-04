import time

from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.config import settings
from app.db import qdrant_client
from app.rag.embeddings import embed_query
from app.rag.llm import get_structured_llm
from app.schemas import InterviewEvaluationOutput, InterviewQuestionOutput

RESUME_COLLECTION = "resume_chunks"


def _retrieve_resume_context(
    user_id: int,
    resume_id: int,
    query_text: str,
    limit: int = 3,
) -> tuple[list[str], list[dict], float]:
    """Query Qdrant resume_chunks filtered strictly by user_id and resume_id."""
    start = time.perf_counter()
    q_vec = embed_query(query_text)
    response = qdrant_client.query_points(
        collection_name=RESUME_COLLECTION,
        query=q_vec,
        query_filter=Filter(
            must=[
                FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                FieldCondition(key="resume_id", match=MatchValue(value=resume_id)),
            ]
        ),
        limit=limit,
    )
    qdrant_ms = round((time.perf_counter() - start) * 1000, 2)

    texts: list[str] = []
    trace_chunks: list[dict] = []
    for pt in response.points:
        payload = pt.payload or {}
        chunk_text = payload.get("text", "")
        section = payload.get("section", "unknown")
        if chunk_text:
            texts.append(f"[{section}] {chunk_text}")
        trace_chunks.append(
            {
                "chunk_id": str(pt.id),
                "query": query_text,
                "section": section,
                "score": round(float(pt.score), 4),
                "text": chunk_text,
            }
        )
    return texts, trace_chunks, qdrant_ms


def generate_opening_question(
    user_id: int,
    resume_id: int,
    job_title: str,
    company: str,
    missing_skills: list[str],
    match_summary: str,
) -> tuple[InterviewQuestionOutput, list[str], dict]:
    """Generate Question #1 grounded in the candidate's resume chunks and target JD gaps."""
    total_start = time.perf_counter()
    query_text = f"{job_title} backend projects experience {' '.join(missing_skills[:3])}".strip()
    chunks, trace_chunks, qdrant_ms = _retrieve_resume_context(user_id, resume_id, query_text)

    llm_start = time.perf_counter()
    structured_llm = get_structured_llm(InterviewQuestionOutput, temperature=0.3)
    evidence_block = "\n".join(f"- {c}" for c in chunks) or "- General software engineering profile"
    prompt = (
        f"You are a senior technical interviewer at {company} interviewing a candidate for '{job_title}'.\n"
        "Ask ONE sharp, realistic opening technical question grounded in the candidate's real projects "
        "or targeting their skill gaps for this role.\n\n"
        f"MATCH SUMMARY: {match_summary or 'Not analyzed yet'}\n"
        f"MISSING SKILLS: {missing_skills}\n"
        f"CANDIDATE RESUME EVIDENCE:\n{evidence_block}\n"
    )
    question_out: InterviewQuestionOutput = structured_llm.invoke(prompt)
    llm_ms = round((time.perf_counter() - llm_start) * 1000, 2)
    total_ms = round((time.perf_counter() - total_start) * 1000, 2)

    trace_data = {
        "pipeline_type": "interview_start",
        "model_name": settings.GEMINI_MODEL,
        "latency_ms": {"qdrant": qdrant_ms, "llm": llm_ms, "total": total_ms},
        "retrieved_chunks": trace_chunks,
    }
    return question_out, chunks, trace_data


def evaluate_answer_and_next(
    user_id: int,
    resume_id: int,
    job_title: str,
    company: str,
    question: str,
    user_answer: str,
    previous_questions: list[str],
    missing_skills: list[str],
    is_final_turn: bool,
) -> tuple[InterviewEvaluationOutput, list[str], dict]:
    """Score the user's answer (1-10), give feedback, and generate the next question if needed."""
    total_start = time.perf_counter()
    query_text = f"{question} {user_answer[:200]}"
    chunks, trace_chunks, qdrant_ms = _retrieve_resume_context(user_id, resume_id, query_text)

    llm_start = time.perf_counter()
    structured_llm = get_structured_llm(InterviewEvaluationOutput, temperature=0.2)
    evidence_block = "\n".join(f"- {c}" for c in chunks) or "- General software engineering profile"
    next_instruction = (
        "This is the FINAL question—set next_question to null/None."
        if is_final_turn
        else "Generate a distinct next_question (do NOT repeat previous questions) probing architecture, SQL/DB, or missing skills."
    )

    prompt = (
        f"You are a senior technical interviewer at {company} for '{job_title}'.\n"
        "Evaluate the candidate's answer objectively on a 1-10 scale, highlight concrete strengths "
        "and specific technical improvements, and follow the next-question instruction.\n\n"
        f"QUESTION ASKED: {question}\n"
        f"CANDIDATE ANSWER: {user_answer}\n"
        f"PREVIOUS QUESTIONS: {previous_questions}\n"
        f"MISSING JD SKILLS: {missing_skills}\n"
        f"CANDIDATE RESUME EVIDENCE:\n{evidence_block}\n\n"
        f"INSTRUCTION: {next_instruction}"
    )
    eval_out: InterviewEvaluationOutput = structured_llm.invoke(prompt)
    if is_final_turn:
        eval_out.next_question = None
    elif not eval_out.next_question:
        eval_out.next_question = (
            f"How would you design and scale the database layer for {job_title} at {company}?"
        )

    llm_ms = round((time.perf_counter() - llm_start) * 1000, 2)
    total_ms = round((time.perf_counter() - total_start) * 1000, 2)

    trace_data = {
        "pipeline_type": "interview_answer",
        "model_name": settings.GEMINI_MODEL,
        "latency_ms": {"qdrant": qdrant_ms, "llm": llm_ms, "total": total_ms},
        "retrieved_chunks": trace_chunks,
    }
    return eval_out, chunks, trace_data
