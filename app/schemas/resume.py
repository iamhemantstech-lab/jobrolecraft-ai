from datetime import datetime

from pydantic import BaseModel, ConfigDict

from .rag import ParsedResumeSchema


class ResumeUploadResponse(BaseModel):
    id: int
    file_name: str
    status: str
    message: str = "Resume upload accepted and queued for background processing"


class ResumeListItem(BaseModel):
    id: int
    file_name: str
    mongo_doc_id: str | None = None
    status: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeDetailResponse(ResumeListItem):
    parsed_data: ParsedResumeSchema | None = None
