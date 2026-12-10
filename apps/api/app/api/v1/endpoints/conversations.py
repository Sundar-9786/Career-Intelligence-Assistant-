from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from app.dependencies.services import get_conversation_service
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationSummary,
    ConversationUpdateRequest,
    JobPostingResponse,
    JobPostingsReplaceRequest,
)
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])


class ConversationCreateResponse(BaseModel):
    conversation: ConversationSummary
    job_postings: list[JobPostingResponse]


@router.post("", response_model=ConversationCreateResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreateRequest,
    service: ConversationService = Depends(get_conversation_service),
) -> dict:
    """Create a new chat session linked to a resume and optional job postings."""
    return service.create_conversation(payload)


@router.get("", response_model=list[ConversationSummary])
def list_conversations(
    user_id: str = Query(..., min_length=1, max_length=128),
    service: ConversationService = Depends(get_conversation_service),
) -> list[dict]:
    """List a user's conversations ordered by most recently updated."""
    return service.list_conversations(user_id)


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: str,
    service: ConversationService = Depends(get_conversation_service),
) -> dict:
    """Load full conversation history, job postings, and analyses."""
    return service.get_conversation_detail(conversation_id)


@router.patch("/{conversation_id}", response_model=ConversationSummary)
def update_conversation(
    conversation_id: str,
    payload: ConversationUpdateRequest,
    service: ConversationService = Depends(get_conversation_service),
) -> dict:
    """Swap the attached resume (clearing stale analyses) or rename a chat."""
    return service.update_conversation(conversation_id, payload)


@router.put("/{conversation_id}/jobs", response_model=list[JobPostingResponse])
def replace_job_postings(
    conversation_id: str,
    payload: JobPostingsReplaceRequest,
    service: ConversationService = Depends(get_conversation_service),
) -> list[dict]:
    """Add, update, or clear job postings for an existing conversation."""
    return service.replace_job_postings(conversation_id, payload)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    service: ConversationService = Depends(get_conversation_service),
) -> None:
    """Delete a conversation and its cascaded messages/jobs/analyses."""
    service.delete_conversation(conversation_id)
