from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ResumeSummary(BaseModel):
    """Lightweight resume list item."""

    id: str
    user_id: str
    file_name: str
    created_at: datetime


class ResumeResponse(ResumeSummary):
    """Full extracted resume payload returned after upload or fetch."""

    resume_markdown: str
    resume_qwen_json: dict[str, Any]
    extraction_usage: dict[str, Any] | None = None
