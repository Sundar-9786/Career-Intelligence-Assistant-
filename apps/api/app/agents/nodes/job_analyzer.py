import time
from typing import Any

from langchain_core.messages import HumanMessage

from app.agents.prompts.templates import build_full_resume_context
from app.agents.state import CareerState
from app.services.observability import extract_usage_entry


def make_analyze_jobs_node(structured_analyzer: Any):
    """Build on-demand job analysis node returning structured JobFitAnalysis items."""

    def analyze_jobs(state: CareerState) -> dict[str, Any]:
        full_resume = build_full_resume_context(
            state["resume_markdown"],
            state["resume_qwen_json"],
        )
        analyses: list[dict[str, Any]] = []
        usages: list[dict[str, Any]] = []

        for idx, jd_text in enumerate(state["job_postings"], start=1):
            label = f"Job #{idx}"
            prompt = (
                f"Analyze the candidate resume against {label}.\n\n"
                f"{full_resume}\n\n"
                f"=== {label} DESCRIPTION ===\n{jd_text}"
            )
            t0 = time.perf_counter()
            out = structured_analyzer.invoke([HumanMessage(content=prompt)])
            elapsed = time.perf_counter() - t0

            if isinstance(out, dict):
                if out.get("raw") is not None:
                    usages.append(
                        extract_usage_entry(f"analyze_jobs ({label})", out["raw"], elapsed_s=elapsed)
                    )
                if out.get("parsing_error") is not None:
                    raise out["parsing_error"]
                parsed = out["parsed"]
            else:
                parsed = out

            parsed.job_label = label
            analyses.append(parsed.model_dump())

        return {"job_analyses": analyses, "usage_entries": usages}

    return analyze_jobs
