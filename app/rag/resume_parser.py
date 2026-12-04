from pathlib import Path

from pypdf import PdfReader

from app.rag.llm import get_structured_llm
from app.schemas import ParsedResumeSchema


def extract_text_from_file(file_path: str) -> str:
    """Extract raw plain text from a .pdf or .txt resume file."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        raw_text = "\n".join(p.strip() for p in pages if p.strip())
    elif ext == ".txt":
        raw_text = path.read_text(encoding="utf-8", errors="ignore").strip()
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    if not raw_text:
        raise ValueError("Could not extract any text from the uploaded resume")

    return raw_text


def parse_resume_with_llm(raw_text: str) -> ParsedResumeSchema:
    """Parse raw resume text into a strict ParsedResumeSchema using Gemini."""
    structured_llm = get_structured_llm(ParsedResumeSchema, temperature=0.0)
    prompt = (
        "You are an accurate technical resume parser. Extract structured information from the "
        "resume text below. Only include skills, experience, projects, education, and "
        "certifications explicitly stated in the text—never invent or assume anything.\n\n"
        f"RESUME TEXT:\n{raw_text}"
    )
    return structured_llm.invoke(prompt)


def build_resume_chunks(parsed: ParsedResumeSchema) -> list[dict[str, str]]:
    """Build section-aware semantic chunks so Qdrant search preserves full context."""
    chunks: list[dict[str, str]] = []

    if parsed.summary.strip():
        chunks.append({"section": "summary", "text": f"Summary: {parsed.summary.strip()}"})

    if parsed.skills:
        chunks.append({"section": "skills", "text": f"Technical Skills: {', '.join(parsed.skills)}"})

    for exp in parsed.experience:
        bullets_text = "; ".join(b.strip() for b in exp.bullets if b.strip())
        header = f"{exp.role} at {exp.company}".strip()
        if exp.duration:
            header += f" ({exp.duration})"
        text = f"Experience - {header}: {bullets_text}" if bullets_text else f"Experience - {header}"
        if text.strip():
            chunks.append({"section": "experience", "text": text})

    for proj in parsed.projects:
        tech = f" [Tech: {', '.join(proj.tech_stack)}]" if proj.tech_stack else ""
        bullets_text = "; ".join(b.strip() for b in proj.bullets if b.strip())
        text = f"Project - {proj.name}{tech}: {bullets_text}".strip()
        if text:
            chunks.append({"section": "projects", "text": text})

    for edu in parsed.education:
        parts = [p for p in (edu.degree, edu.institution, edu.year) if p]
        if parts:
            chunks.append({"section": "education", "text": f"Education: {' - '.join(parts)}"})

    if parsed.certifications:
        chunks.append(
            {"section": "certifications", "text": f"Certifications: {', '.join(parsed.certifications)}"}
        )

    return chunks
