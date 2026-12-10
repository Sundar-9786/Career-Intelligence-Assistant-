import time
from typing import Any, Sequence

from langchain_core.messages import HumanMessage

from app.agents.state import CareerState
from app.schemas.analysis import RouteDecision
from app.services.observability import extract_usage_entry


def route_start(state: CareerState) -> Sequence[str] | str:
    """Skip extraction when resume_markdown and resume_qwen_json are already loaded."""
    if state.get("resume_markdown") and state.get("resume_qwen_json"):
        return "route_intent"
    return ["extract_pymupdf", "extract_qwen"]


def make_route_intent_node(intent_router_llm: Any):
    """Classify whether the user's latest query requests on-demand job scoring."""

    def route_intent(state: CareerState) -> dict[str, Any]:
        if not state.get("job_postings") or state.get("job_analyses"):
            return {"run_job_analysis": False}

        last_msg = state["messages"][-1].content
        t0 = time.perf_counter()
        out = intent_router_llm.invoke([HumanMessage(content=str(last_msg))])
        elapsed = time.perf_counter() - t0

        usages: list[dict[str, Any]] = []
        if isinstance(out, dict):
            if out.get("raw") is not None:
                usages.append(extract_usage_entry("route_intent", out["raw"], elapsed_s=elapsed))
            decision: RouteDecision = out["parsed"]
        else:
            decision = out

        return {"run_job_analysis": decision.run_job_analysis, "usage_entries": usages}

    return route_intent


def decide_analysis_or_qa(state: CareerState) -> str:
    """Route to analyze_jobs only when analyses are missing and intent requires scoring."""
    if not state.get("job_analyses") and state.get("run_job_analysis"):
        return "analyze_jobs"
    return "answer_question"
