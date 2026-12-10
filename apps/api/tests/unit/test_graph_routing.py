from langchain_core.messages import AIMessage, HumanMessage

from app.agents.graph import build_career_graph
from app.agents.nodes.router import decide_analysis_or_qa, route_start
from app.core.config import Settings
from app.schemas.analysis import JobFitAnalysis, RouteDecision


class FakeStructuredRunnable:
    """Fake .with_structured_output() runnable for testing LangGraph routing & nodes."""

    def __init__(self, schema_cls, run_scoring: bool = False):
        self.schema_cls = schema_cls
        self.run_scoring = run_scoring
        self.calls = 0

    def invoke(self, _messages):
        self.calls += 1
        raw = AIMessage(
            content="",
            response_metadata={"model_provider": "openai", "model_name": "mock-gpt", "finish_reason": "stop"},
            usage_metadata={"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
        )
        if self.schema_cls is RouteDecision:
            parsed = RouteDecision(run_job_analysis=self.run_scoring)
        else:
            parsed = JobFitAnalysis(
                job_label="Job #1",
                role_title="AI Engineer",
                fit_score=85,
                matching_skills=["Python", "LangGraph"],
                missing_skills=["Kubernetes"],
                experience_alignment="Strong LLM backend fit.",
                interview_focus_areas=["LangGraph state design"],
            )
        return {"raw": raw, "parsed": parsed, "parsing_error": None}


class FakeMainLLM:
    def __init__(self, run_scoring: bool = False):
        self.run_scoring = run_scoring
        self.analyzer = None
        self.router = None
        self.qa_calls = 0

    def with_structured_output(self, schema_cls, **_kwargs):
        runnable = FakeStructuredRunnable(schema_cls, run_scoring=self.run_scoring)
        if schema_cls is RouteDecision:
            self.router = runnable
        else:
            self.analyzer = runnable
        return runnable

    def invoke(self, _messages):
        self.qa_calls += 1
        return AIMessage(
            content="Grounded mock answer.",
            response_metadata={"model_provider": "openai", "model_name": "mock-gpt", "finish_reason": "stop"},
            usage_metadata={"input_tokens": 200, "output_tokens": 30, "total_tokens": 230},
        )


def test_route_start_and_decide_analysis():
    assert route_start({"resume_markdown": "", "resume_qwen_json": {}}) == [
        "extract_pymupdf",
        "extract_qwen",
    ]
    assert route_start({"resume_markdown": "# CV", "resume_qwen_json": {"name": "A"}}) == "route_intent"

    assert decide_analysis_or_qa({"job_analyses": [], "run_job_analysis": False}) == "answer_question"
    assert decide_analysis_or_qa({"job_analyses": [], "run_job_analysis": True}) == "analyze_jobs"
    assert decide_analysis_or_qa({"job_analyses": [{"job_label": "Job #1"}], "run_job_analysis": True}) == "answer_question"


def test_graph_skips_analyze_jobs_when_not_requested():
    fake_llm = FakeMainLLM(run_scoring=False)
    graph = build_career_graph(main_llm=fake_llm, qwen_llm=object(), settings=Settings())

    result = graph.invoke(
        {
            "resume_path": "resume.pdf",
            "resume_markdown": "# Jane Doe\nPython, LangGraph",
            "resume_qwen_json": {"candidate": {"name": "Jane Doe"}},
            "job_postings": ["AI Engineer JD"],
            "job_analyses": [],
            "messages": [HumanMessage(content="What skills am I missing for Job #1?")],
            "usage_entries": [],
        }
    )

    assert result["messages"][-1].content == "Grounded mock answer."
    assert result["job_analyses"] == []
    assert fake_llm.analyzer.calls == 0
    assert fake_llm.router.calls == 1
    assert fake_llm.qa_calls == 1


def test_graph_runs_analyze_jobs_on_demand():
    fake_llm = FakeMainLLM(run_scoring=True)
    graph = build_career_graph(main_llm=fake_llm, qwen_llm=object(), settings=Settings())

    result = graph.invoke(
        {
            "resume_path": "resume.pdf",
            "resume_markdown": "# Jane Doe\nPython, LangGraph",
            "resume_qwen_json": {"candidate": {"name": "Jane Doe"}},
            "job_postings": ["AI Engineer JD 1", "AI Engineer JD 2"],
            "job_analyses": [],
            "messages": [HumanMessage(content="Score and compare all jobs")],
            "usage_entries": [],
        }
    )

    assert len(result["job_analyses"]) == 2
    assert result["job_analyses"][0]["job_label"] == "Job #1"
    assert result["job_analyses"][1]["job_label"] == "Job #2"
    assert fake_llm.analyzer.calls == 2
    assert fake_llm.qa_calls == 1


def test_graph_handles_zero_job_postings_without_router_or_scoring():
    fake_llm = FakeMainLLM(run_scoring=True)
    graph = build_career_graph(main_llm=fake_llm, qwen_llm=object(), settings=Settings())

    result = graph.invoke(
        {
            "resume_path": "resume.pdf",
            "resume_markdown": "# Jane Doe\nPython, LangGraph",
            "resume_qwen_json": {"candidate": {"name": "Jane Doe"}},
            "job_postings": [],
            "job_analyses": [],
            "messages": [HumanMessage(content="Review my resume and suggest interview prep.")],
            "usage_entries": [],
        }
    )

    assert result["messages"][-1].content == "Grounded mock answer."
    assert result["job_analyses"] == []
    assert fake_llm.router.calls == 0
    assert fake_llm.analyzer.calls == 0
    assert fake_llm.qa_calls == 1
