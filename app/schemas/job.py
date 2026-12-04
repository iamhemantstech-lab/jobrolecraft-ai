from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from .rag import ParsedJDSchema


class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200, description="Target role title")
    company: str = Field(..., min_length=2, max_length=200, description="Company name")
    experience_level: str | None = Field(
        default=None, max_length=50, description="e.g. Junior, Mid, Senior"
    )
    description: str = Field(
        ..., min_length=20, description="Full raw job description text"
    )


class JobListItem(BaseModel):
    id: int
    title: str
    company: str
    experience_level: str | None = None
    mongo_doc_id: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobDetailResponse(JobListItem):
    parsed_data: ParsedJDSchema | None = None
