import re
import time

from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.config import settings
from app.db import qdrant_client
from app.rag.embeddings import embed_query
from app.rag.llm import get_structured_llm
from app.schemas import MatchAnalysisLLMOutput

RESUME_COLLECTION = "resume_chunks"


def _skill_present(skill: str, normalized_skills: set[str], resume_corpus: str) -> bool:
    """Check whether a skill matches normalized skill tags or appears in resume text."""
    token = skill.strip().lower()
    if not token:
        return False
    if token in normalized_skills:
        return True
    pattern = r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])"
    return bool(re.search(pattern, resume_corpus))


def _compute_keyword_signals(
    parsed_resume: dict,
    must_have: list[str],
    nice_to_have: list[str],
    retrieved_texts: list[str],
) -> tuple[float, list[str], list[str]]:
    """Compute weighted skill overlap score and matched/missing skill lists."""
    normalized_skills = {s.strip().lower() for s in parsed_resume.get("skills", []) if s.strip()}
    corpus_parts = [parsed_resume.get("summary", ""), *retrieved_texts]
    resume_corpus = " ".join(corpus_parts).lower()

    matched: list[str] = []
    missing_must: list[str] = []

    must_hits = 0
    for skill in must_have:
        if _skill_present(skill, normalized_skills, resume_corpus):
            must_hits += 1
            matched.append(skill)
        else:
            missing_must.append(skill)

    nice_hits = 0
    for skill in nice_to_have:
        if _skill_present(skill, normalized_skills, resume_corpus):
            nice_hits += 1
            if skill not in matched:
                matched.append(skill)

    must_ratio = (must_hits / len(must_have)) if must_have else 1.0
    nice_ratio = (nice_hits / len(nice_to_have)) if nice_to_have else 1.0

    if must_have and nice_to_have:
        keyword_score = (0.75 * must_ratio + 0.25 * nice_ratio) * 100.0
    elif must_have:
        keyword_score = must_ratio * 100.0
    else:
        keyword_score = nice_ratio * 100.0

    return round(keyword_score, 1), matched, missing_must


def run_hybrid_match(
    user_id: int,
    resume_id: int,
    parsed_resume: dict,
    parsed_jd: dict,
) -> tuple[dict, dict]:
    """
    Execute hybrid resume-to-JD matching:
    1. Filter Qdrant resume_chunks strictly by user_id + resume_id.
    2. Retrieve top semantic matches for each JD requirement.
    3. Combine semantic similarity with exact skill keyword overlap.
    4. Generate grounded citations & bullet rewrites via Gemini structured output.
    """
    total_start = time.perf_counter()

    must_have = parsed_jd.get("must_have_skills", [])
    nice_to_have = parsed_jd.get("nice_to_have_skills", [])
    responsibilities = parsed_jd.get("responsibilities", [])

    queries = [*must_have, *nice_to_have, *responsibilities[:5]]
    if not queries:
        queries = ["overall backend software engineering experience"]

    user_filter = Filter(
        must=[
            FieldCondition(key="user_id", match=MatchValue(value=user_id)),
            FieldCondition(key="resume_id", match=MatchValue(value=resume_id)),
        ]
    )

    qdrant_start = time.perf_counter()
    trace_chunks: list[dict] = []
    seen_texts: set[str] = set()
    unique_evidence_lines: list[str] = []
    top_scores: list[float] = []

    for req in queries:
        q_vec = embed_query(req)
        response = qdrant_client.query_points(
            collection_name=RESUME_COLLECTION,
            query=q_vec,
            query_filter=user_filter,
            limit=2,
        )
        points = response.points
        if points:
            top_scores.append(float(points[0].score))
        for pt in points:
            payload = pt.payload or {}
            chunk_text = payload.get("text", "")
            section = payload.get("section", "unknown")
            score = round(float(pt.score), 4)
            trace_chunks.append(
                {
                    "chunk_id": str(pt.id),
                    "query": req,
                    "section": section,
                    "score": score,
                    "text": chunk_text,
                }
            )
            if chunk_text and chunk_text not in seen_texts:
                seen_texts.add(chunk_text)
                unique_evidence_lines.append(f"[{section}] {chunk_text}")

    qdrant_ms = round((time.perf_counter() - qdrant_start) * 1000, 2)

    semantic_score = round((sum(top_scores) / len(top_scores)) * 100.0, 1) if top_scores else 0.0
    keyword_score, matched_skills, missing_must = _compute_keyword_signals(
        parsed_resume=parsed_resume,
        must_have=must_have,
        nice_to_have=nice_to_have,
        retrieved_texts=list(seen_texts),
    )
    overall_score = round(0.55 * keyword_score + 0.45 * semantic_score, 1)

    llm_start = time.perf_counter()
    structured_llm = get_structured_llm(MatchAnalysisLLMOutput, temperature=0.0)
    evidence_block = "\n".join(f"- {line}" for line in unique_evidence_lines) or "- No chunks retrieved."
    prompt = (
        "You are a technical recruiter evaluating resume fit strictly from retrieved evidence. "
        "Do NOT invent skills or experience not present in the retrieved resume chunks.\n\n"
        f"MUST-HAVE SKILLS: {must_have}\n"
        f"NICE-TO-HAVE SKILLS: {nice_to_have}\n"
        f"RESPONSIBILITIES: {responsibilities}\n"
        f"EXACT MATCHED SKILLS: {matched_skills}\n"
        f"MISSING MUST-HAVE SKILLS DETECTED: {missing_must}\n\n"
        f"RETRIEVED RESUME CHUNKS:\n{evidence_block}\n\n"
        "Provide:\n"
        "1. A concise fit summary.\n"
        "2. Matched evidence items citing exact quotes/facts from the retrieved resume chunks.\n"
        "3. Missing skills list.\n"
        "4. Concrete bullet rewrite suggestions improving alignment without fabricating experience."
    )
    llm_result: MatchAnalysisLLMOutput = structured_llm.invoke(prompt)
    llm_ms = round((time.perf_counter() - llm_start) * 1000, 2)
    total_ms = round((time.perf_counter() - total_start) * 1000, 2)

    report_data = {
        "overall_score": overall_score,
        "keyword_score": keyword_score,
        "semantic_score": semantic_score,
        "matched_skills": matched_skills,
        **llm_result.model_dump(),
    }

    trace_data = {
        "pipeline_type": "hybrid_match",
        "model_name": settings.GEMINI_MODEL,
        "latency_ms": {
            "qdrant": qdrant_ms,
            "llm": llm_ms,
            "total": total_ms,
        },
        "retrieved_chunks": trace_chunks,
    }

    return report_data, trace_data
