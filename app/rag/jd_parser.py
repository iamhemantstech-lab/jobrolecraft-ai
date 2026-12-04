from app.rag.llm import get_structured_llm
from app.schemas import ParsedJDSchema


def parse_jd_with_llm(title: str, company: str, raw_description: str) -> ParsedJDSchema:
    """Extract must-have skills, nice-to-have skills, and responsibilities from a JD."""
    structured_llm = get_structured_llm(ParsedJDSchema, temperature=0.0)
    prompt = (
        "You are an accurate technical job description analyzer. Extract the must-have skills, "
        "nice-to-have skills, and key responsibilities from the job posting below. Keep skill "
        "names concise (e.g., 'Python', 'FastAPI', 'MySQL', 'Docker').\n\n"
        f"ROLE: {title} at {company}\n\n"
        f"JOB DESCRIPTION:\n{raw_description}"
    )
    return structured_llm.invoke(prompt)


def build_jd_chunks(parsed: ParsedJDSchema) -> list[dict[str, str]]:
    """Build requirement-level chunks for Qdrant job_chunks indexing."""
    chunks: list[dict[str, str]] = []

    for skill in parsed.must_have_skills:
        clean = skill.strip()
        if clean:
            chunks.append({"requirement_type": "must_have", "text": f"Must-have skill: {clean}"})

    for skill in parsed.nice_to_have_skills:
        clean = skill.strip()
        if clean:
            chunks.append(
                {"requirement_type": "nice_to_have", "text": f"Nice-to-have skill: {clean}"}
            )

    for resp in parsed.responsibilities:
        clean = resp.strip()
        if clean:
            chunks.append({"requirement_type": "responsibility", "text": f"Responsibility: {clean}"})

    return chunks
