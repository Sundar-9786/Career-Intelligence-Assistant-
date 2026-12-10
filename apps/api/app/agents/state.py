import operator
from typing import Annotated, Any

from langgraph.graph import MessagesState


class CareerState(MessagesState):
    """Shared LangGraph state across resume extraction, scoring, and Q&A."""

    resume_path: str
    resume_markdown: str
    resume_qwen_json: dict[str, Any]
    job_postings: list[str]
    job_analyses: list[dict[str, Any]]
    run_job_analysis: bool
    usage_entries: Annotated[list[dict[str, Any]], operator.add]
