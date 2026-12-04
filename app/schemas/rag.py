from pydantic import BaseModel, Field


class ExperienceItem(BaseModel):
    company: str = Field(default="", description="Employer or organization name")
    role: str = Field(default="", description="Job title or role held")
    duration: str = Field(default="", description="Employment dates or duration")
    bullets: list[str] = Field(
        default_factory=list,
        description="Key responsibilities and measurable achievements",
    )


class ProjectItem(BaseModel):
    name: str = Field(default="", description="Project title")
    tech_stack: list[str] = Field(
        default_factory=list,
        description="Technologies, frameworks, and databases used",
    )
    bullets: list[str] = Field(
        default_factory=list,
        description="What was built and key technical highlights",
    )


class EducationItem(BaseModel):
    institution: str = Field(default="", description="University or school name")
    degree: str = Field(default="", description="Degree or certification program")
    year: str = Field(default="", description="Graduation year or timeframe")


class ParsedResumeSchema(BaseModel):
    summary: str = Field(default="", description="Brief professional summary")
    skills: list[str] = Field(
        default_factory=list,
        description="Normalized list of technical and domain skills",
    )
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class ParsedJDSchema(BaseModel):
    must_have_skills: list[str] = Field(
        default_factory=list,
        description="Required core technical and domain skills",
    )
    nice_to_have_skills: list[str] = Field(
        default_factory=list,
        description="Preferred or bonus skills",
    )
    responsibilities: list[str] = Field(
        default_factory=list,
        description="Key day-to-day job responsibilities and expectations",
    )


class MatchedEvidence(BaseModel):
    requirement: str = Field(..., description="Job requirement being evaluated")
    resume_evidence: str = Field(
        ...,
        description="Exact quote or grounded summary from retrieved resume chunks",
    )
    similarity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence/similarity score from 0.0 to 1.0",
    )


class BulletRewrite(BaseModel):
    original: str = Field(..., description="Original resume bullet or weak phrasing")
    improved: str = Field(
        ...,
        description="Tailored rewrite aligned with the JD without inventing fake experience",
    )
    reason: str = Field(..., description="Why this rewrite strengthens alignment")


class MatchAnalysisLLMOutput(BaseModel):
    summary: str = Field(..., description="Concise overall fit assessment")
    matched_items: list[MatchedEvidence] = Field(default_factory=list)
    missing_skills: list[str] = Field(
        default_factory=list,
        description="Required JD skills missing or weak in the resume",
    )
    bullet_rewrites: list[BulletRewrite] = Field(default_factory=list)


class InterviewQuestionOutput(BaseModel):
    question: str = Field(..., description="Targeted interview question")
    focus_area: str = Field(
        ...,
        description="Skill, project, or JD gap this question tests",
    )


class InterviewEvaluationOutput(BaseModel):
    score: float = Field(..., ge=1.0, le=10.0, description="Answer score from 1 to 10")
    feedback: str = Field(..., description="Constructive technical feedback")
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    next_question: str | None = Field(
        default=None,
        description="Next follow-up question, or None if interview is complete",
    )
