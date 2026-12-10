from fastapi import APIRouter, Depends

from app.dependencies.services import get_conversation_service
from app.schemas.chat import ChatMessageRequest, ChatTurnResponse
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["chat"])


@router.post("/{conversation_id}/messages", response_model=ChatTurnResponse)
def send_chat_message(
    conversation_id: str,
    payload: ChatMessageRequest,
    service: ConversationService = Depends(get_conversation_service),
) -> ChatTurnResponse:
    """Send a question in a conversation and receive grounded AI analysis + telemetry."""
    return service.send_message(conversation_id, payload)
