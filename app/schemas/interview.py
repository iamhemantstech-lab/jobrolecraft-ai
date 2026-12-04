from datetime import datetime

from pydantic import BaseModel, Field


class InterviewStartRequest(BaseModel):
    application_id: int
    num_questions: int = Field(default=3, ge=1, le=10)


class InterviewAnswerRequest(BaseModel):
    answer: str = Field(..., min_length=5, max_length=5000)


class InterviewTurn(BaseModel):
    turn_number: int
    question: str
    focus_area: str
    user_answer: str | None = None
    score: float | None = None
    feedback: str | None = None
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    referenced_chunks: list[str] = Field(default_factory=list)


class InterviewSessionResponse(BaseModel):
    session_id: int
    application_id: int
    status: str
    num_questions: int
    avg_answer_score: float | None = None
    turns: list[InterviewTurn]
    current_question: str | None = None
    created_at: datetime
