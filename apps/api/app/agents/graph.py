from typing import Any

from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from app.agents.nodes.extractors import extract_pymupdf, make_extract_qwen_node
from app.agents.nodes.job_analyzer import make_analyze_jobs_node
from app.agents.nodes.qa_assistant import make_answer_question_node
from app.agents.nodes.router import (
    decide_analysis_or_qa,
    make_route_intent_node,
    route_start,
)
from app.agents.state import CareerState
from app.core.config import Settings, get_settings
from app.schemas.analysis import JobFitAnalysis, RouteDecision


def get_main_llm(settings: Settings) -> ChatOpenAI:
    """Create main OpenAI chat model with response headers enabled for timing."""
    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key or None,
        include_response_headers=True,
    )


def get_qwen_llm(settings: Settings) -> ChatGroq:
    """Create Groq Qwen vision model configured for non-thinking JSON output."""
    return ChatGroq(
        model=settings.groq_vision_model,
        api_key=settings.groq_api_key or None,
        temperature=0.0,
        reasoning_effort="none",
        model_kwargs={"response_format": {"type": "json_object"}},
    )


def get_title_llm(settings: Settings) -> ChatGroq:
    """Create Groq title-generator model using openai/gpt-oss-120b."""
    return ChatGroq(
        model=settings.groq_title_model,
        api_key=settings.groq_api_key or None,
        temperature=0.1,
        reasoning_effort="low",
        reasoning_format="hidden",
        max_tokens=256,
    )


def build_career_graph(
    main_llm: Any = None,
    qwen_llm: Any = None,
    settings: Settings | None = None,
):
    """Build and compile the Career Intelligence LangGraph workflow."""
    cfg = settings or get_settings()
    main = main_llm or get_main_llm(cfg)
    qwen = qwen_llm or get_qwen_llm(cfg)

    structured_analyzer = main.with_structured_output(JobFitAnalysis, include_raw=True)
    intent_router = main.with_structured_output(RouteDecision, include_raw=True)

    builder = StateGraph(CareerState)
    builder.add_node("extract_pymupdf", extract_pymupdf)
    builder.add_node("extract_qwen", make_extract_qwen_node(qwen, cfg))
    builder.add_node("route_intent", make_route_intent_node(intent_router))
    builder.add_node("analyze_jobs", make_analyze_jobs_node(structured_analyzer))
    builder.add_node("answer_question", make_answer_question_node(main))

    builder.add_conditional_edges(
        START,
        route_start,
        ["extract_pymupdf", "extract_qwen", "route_intent"],
    )
    builder.add_edge("extract_pymupdf", "route_intent")
    builder.add_edge("extract_qwen", "route_intent")
    builder.add_conditional_edges(
        "route_intent",
        decide_analysis_or_qa,
        {"analyze_jobs": "analyze_jobs", "answer_question": "answer_question"},
    )
    builder.add_edge("analyze_jobs", "answer_question")
    builder.add_edge("answer_question", END)

    return builder.compile()
