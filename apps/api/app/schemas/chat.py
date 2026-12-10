from typing import Any

from pydantic import BaseModel, Field

from app.schemas.analysis import JobFitAnalysis


class ChatMessageRequest(BaseModel):
    """User message sent to an existing conversation."""

    user_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=8000)


class UsageEntry(BaseModel):
    """Token, model, and timing telemetry for one LLM call."""

    step: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    reasoning_effort: str = "N/A"
    reasoning_tokens: int = 0
    cached_tokens: int = 0
    total_time_s: float | None = None
    finish_reason: str = "N/A"


class ChatTurnResponse(BaseModel):
    """Assistant reply + any newly computed analyses and telemetry."""

    conversation_id: str
    conversation_title: str | None = None
    reply: str
    ran_job_analysis: bool
    job_analyses: list[JobFitAnalysis] = Field(default_factory=list)
    usage: list[UsageEntry] = Field(default_factory=list)
    totals: dict[str, Any] = Field(default_factory=dict)
