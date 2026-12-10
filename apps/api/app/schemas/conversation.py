from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.analysis import JobFitAnalysis


class ConversationCreateRequest(BaseModel):
    """Payload to start a new chat with a resume and optional job postings."""

    user_id: str = Field(min_length=1, max_length=128)
    resume_id: str = Field(min_length=1)
    title: str = Field(default="New Chat", min_length=1, max_length=200)
    job_postings: list[str] = Field(default_factory=list, max_length=10)


class ConversationUpdateRequest(BaseModel):
    """Payload to swap the attached resume or rename a conversation."""

    resume_id: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)


class JobPostingsReplaceRequest(BaseModel):
    """Payload to set or update the optional list of job postings in a chat."""

    job_postings: list[str] = Field(default_factory=list, max_length=10)


class JobPostingResponse(BaseModel):
    """Stored job posting attached to a conversation."""

    id: str
    job_number: int
    job_label: str
    title: str | None = None
    raw_text: str
    created_at: datetime


class ConversationSummary(BaseModel):
    """Sidebar conversation entry."""

    id: str
    user_id: str
    resume_id: str | None = None
    title: str
    created_at: datetime
    updated_at: datetime


class MessageItem(BaseModel):
    """Stored chat message."""

    id: str
    role: str
    content: str
    metadata: dict = Field(default_factory=dict)
    created_at: datetime


class ConversationDetailResponse(BaseModel):
    """Full conversation snapshot for reloading a session."""

    conversation: ConversationSummary
    resume_id: str | None = None
    resume_file_name: str | None = None
    job_postings: list[JobPostingResponse]
    job_analyses: list[JobFitAnalysis]
    messages: list[MessageItem]
