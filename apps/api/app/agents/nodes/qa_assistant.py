import time
from typing import Any

from langchain_core.messages import SystemMessage

from app.agents.prompts.templates import build_full_resume_context, build_qa_system_prompt
from app.agents.state import CareerState
from app.services.observability import extract_usage_entry


def make_answer_question_node(llm: Any):
    """Build conversational Q&A node grounded in full resume, job postings, and analyses."""

    def answer_question(state: CareerState) -> dict[str, Any]:
        full_resume = build_full_resume_context(
            state["resume_markdown"],
            state["resume_qwen_json"],
        )
        system_prompt = build_qa_system_prompt(
            full_resume=full_resume,
            job_postings=state["job_postings"],
            job_analyses=state.get("job_analyses", []),
        )
        t0 = time.perf_counter()
        response = llm.invoke([SystemMessage(content=system_prompt), *state["messages"]])
        elapsed = time.perf_counter() - t0

        usage = extract_usage_entry("answer_question", response, elapsed_s=elapsed)
        return {"messages": [response], "usage_entries": [usage]}

    return answer_question
