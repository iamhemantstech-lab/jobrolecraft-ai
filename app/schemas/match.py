from datetime import datetime

from pydantic import BaseModel

from .rag import BulletRewrite, MatchedEvidence


class MatchRequest(BaseModel):
    resume_id: int
    job_id: int


class MatchReportResponse(BaseModel):
    application_id: int
    resume_id: int
    job_id: int
    overall_score: float
    keyword_score: float
    semantic_score: float
    matched_skills: list[str]
    summary: str
    matched_items: list[MatchedEvidence]
    missing_skills: list[str]
    bullet_rewrites: list[BulletRewrite]
    trace_id: str | None = None


class RetrievedChunkTrace(BaseModel):
    chunk_id: str
    query: str
    section: str
    score: float
    text: str


class RagTraceResponse(BaseModel):
    id: str
    user_id: int
    pipeline_type: str
    application_id: int | None = None
    model_name: str
    latency_ms: dict[str, float]
    retrieved_chunks: list[RetrievedChunkTrace]
    created_at: datetime
