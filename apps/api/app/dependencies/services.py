from functools import lru_cache

from fastapi import Depends

from app.agents.graph import build_career_graph, get_qwen_llm, get_title_llm
from app.core.config import get_settings
from app.repositories.conversation_repo import ConversationRepository
from app.repositories.resume_repo import ResumeRepository
from app.repositories.supabase_client import get_supabase_client
from app.services.conversation_service import ConversationService
from app.services.resume_service import ResumeService


@lru_cache
def get_compiled_graph():
    """Cache the compiled LangGraph instance across requests."""
    return build_career_graph(settings=get_settings())


def get_resume_service() -> ResumeService:
    """FastAPI dependency providing ResumeService."""
    settings = get_settings()
    client = get_supabase_client()
    return ResumeService(
        repo=ResumeRepository(client),
        qwen_llm=get_qwen_llm(settings),
        settings=settings,
    )


def get_conversation_service(
    graph=Depends(get_compiled_graph),
) -> ConversationService:
    """FastAPI dependency providing ConversationService."""
    settings = get_settings()
    client = get_supabase_client()
    return ConversationService(
        conv_repo=ConversationRepository(client),
        resume_repo=ResumeRepository(client),
        graph=graph,
        title_llm=get_title_llm(settings),
    )
