import time
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.exceptions import BadRequestError
from app.core.logging import get_logger
from app.repositories.conversation_repo import ConversationRepository
from app.repositories.resume_repo import ResumeRepository
from app.schemas.chat import ChatMessageRequest, ChatTurnResponse
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationUpdateRequest,
    JobPostingsReplaceRequest,
)
from app.services.observability import extract_usage_entry, summarize_usage

logger = get_logger(__name__)
_DEFAULT_TITLES = {"", "New Chat", "New Career Analysis"}


class ConversationService:
    """Orchestrates conversation lifecycle, LangGraph execution, and DB persistence."""

    def __init__(
        self,
        conv_repo: ConversationRepository,
        resume_repo: ResumeRepository,
        graph: Any,
        title_llm: Any = None,
    ) -> None:
        self._conv_repo = conv_repo
        self._resume_repo = resume_repo
        self._graph = graph
        self._title_llm = title_llm

    def create_conversation(self, payload: ConversationCreateRequest) -> dict[str, Any]:
        """Verify resume exists, then create conversation with optional job postings."""
        self._resume_repo.get_by_id(payload.resume_id)
        cleaned_jobs = [jd.strip() for jd in payload.job_postings if jd.strip()]
        return self._conv_repo.create_conversation(
            user_id=payload.user_id,
            resume_id=payload.resume_id,
            title=payload.title,
            job_postings=cleaned_jobs,
        )

    def list_conversations(self, user_id: str) -> list[dict[str, Any]]:
        return self._conv_repo.list_by_user(user_id)

    def get_conversation_detail(self, conversation_id: str) -> dict[str, Any]:
        detail = self._conv_repo.get_detail(conversation_id)
        resume = detail.get("resume")
        return {
            "conversation": detail["conversation"],
            "resume_id": resume["id"] if resume else None,
            "resume_file_name": resume["file_name"] if resume else None,
            "job_postings": detail["job_postings"],
            "job_analyses": detail["job_analyses"],
            "messages": detail["messages"],
        }

    def update_conversation(
        self,
        conversation_id: str,
        payload: ConversationUpdateRequest,
    ) -> dict[str, Any]:
        """Update attached resume (clearing stale analyses) or conversation title."""
        if payload.resume_id is not None:
            self._resume_repo.get_by_id(payload.resume_id)
        cleaned_title: str | None = None
        if payload.title is not None:
            cleaned_title = payload.title.strip()
            if not cleaned_title:
                raise BadRequestError("Conversation title cannot be empty.")
        return self._conv_repo.update_conversation(
            conversation_id=conversation_id,
            resume_id=payload.resume_id,
            title=cleaned_title,
        )

    def replace_job_postings(
        self,
        conversation_id: str,
        payload: JobPostingsReplaceRequest,
    ) -> list[dict[str, Any]]:
        """Add or replace optional job postings on an existing conversation."""
        self._conv_repo.get_detail(conversation_id)
        cleaned_jobs = [jd.strip() for jd in payload.job_postings if jd.strip()]
        return self._conv_repo.replace_job_postings(conversation_id, cleaned_jobs)

    def delete_conversation(self, conversation_id: str) -> None:
        self._conv_repo.delete_conversation(conversation_id)

    def _generate_title(self, first_message: str) -> tuple[str, dict[str, Any] | None]:
        """Generate a short 3-5 word topic title via Groq openai/gpt-oss-120b with fallback."""
        fallback = " ".join(first_message.split()[:5]).strip(" ?!.,:")[:60] or "Career Chat"
        if not self._title_llm:
            return fallback, None

        try:
            prompt = [
                SystemMessage(
                    content=(
                        "You write short 3 to 5 word sidebar titles for a Career Assistant app.\n"
                        "Rules:\n"
                        "- Output ONLY a 3 to 5 word noun-phrase topic title.\n"
                        "- NEVER answer the user's message.\n"
                        "- NEVER ask a follow-up question.\n"
                        "- No quotes, no markdown, no trailing punctuation (? . !).\n\n"
                        "Examples:\n"
                        'User message: "Give me 5 tailored interview questions based on my projects." -> Project-Based Interview Questions\n'
                        'User message: "What skills am I missing for Job #1?" -> Job #1 Skill Gaps\n'
                        'User message: "Review my resume and suggest bullet improvements." -> Resume Bullet Improvements'
                    )
                ),
                HumanMessage(
                    content=(
                        "Create a 3 to 5 word topic title for this user message:\n"
                        f'User message: """{first_message[:500]}"""'
                    )
                ),
            ]
            t0 = time.perf_counter()
            resp = self._title_llm.invoke(prompt)
            elapsed = time.perf_counter() - t0
            usage = extract_usage_entry("generate_title", resp, elapsed_s=elapsed)
            cleaned = (
                str(resp.content)
                .strip()
                .splitlines()[0]
                .strip("\"'`*# ")
                .rstrip("?!.:")
                [:100]
            )
            return (cleaned or fallback), usage
        except Exception as exc:
            logger.warning("title_generation_failed", extra={"extra_data": {"error": str(exc)}})
            return fallback, None

    def send_message(self, conversation_id: str, payload: ChatMessageRequest) -> ChatTurnResponse:
        """Load conversation from DB, invoke LangGraph, and persist new state & messages."""
        detail = self._conv_repo.get_detail(conversation_id)
        resume = detail.get("resume")
        if not resume:
            raise BadRequestError("Please upload or select a resume PDF before chatting.")

        history = [
            HumanMessage(content=m["content"])
            if m["role"] == "user"
            else AIMessage(content=m["content"])
            for m in detail["messages"]
        ]
        history.append(HumanMessage(content=payload.message))

        had_analyses = bool(detail["job_analyses"])
        graph_input = {
            "resume_path": resume["file_name"],
            "resume_markdown": resume["resume_markdown"],
            "resume_qwen_json": resume["resume_qwen_json"],
            "job_postings": [j["raw_text"] for j in detail["job_postings"]],
            "job_analyses": detail["job_analyses"],
            "messages": history,
            "usage_entries": [],
        }

        result = self._graph.invoke(graph_input)
        reply_text = str(result["messages"][-1].content)
        analyses = result.get("job_analyses", [])
        ran_analysis = (not had_analyses) and bool(analyses)

        if ran_analysis:
            self._conv_repo.upsert_job_analyses(
                conversation_id=conversation_id,
                job_rows=detail["job_postings"],
                analyses=analyses,
            )

        usage_entries = list(result.get("usage_entries", []))
        conv_title = detail["conversation"]["title"]
        if not detail["messages"] and conv_title in _DEFAULT_TITLES:
            new_title, title_usage = self._generate_title(payload.message)
            self._conv_repo.update_conversation(conversation_id, title=new_title)
            conv_title = new_title
            if title_usage is not None:
                usage_entries.append(title_usage)

        totals = summarize_usage(usage_entries)

        self._conv_repo.add_message(conversation_id, "user", payload.message)
        self._conv_repo.add_message(
            conversation_id,
            "assistant",
            reply_text,
            metadata={"usage": usage_entries, "totals": totals},
        )

        return ChatTurnResponse(
            conversation_id=conversation_id,
            conversation_title=conv_title,
            reply=reply_text,
            ran_job_analysis=ran_analysis,
            job_analyses=analyses,
            usage=usage_entries,
            totals=totals,
        )
