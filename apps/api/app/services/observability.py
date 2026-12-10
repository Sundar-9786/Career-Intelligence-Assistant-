from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)


def extract_usage_entry(
    step: str,
    response: Any,
    elapsed_s: float | None = None,
) -> dict[str, Any]:
    """Extract normalized token, model, reasoning, and timing metrics from an AIMessage."""
    resp_meta = getattr(response, "response_metadata", {}) or {}
    usage_meta = getattr(response, "usage_metadata", {}) or {}
    token_usage = resp_meta.get("token_usage", {}) or {}
    headers = resp_meta.get("headers", {}) or {}

    input_tokens = usage_meta.get("input_tokens") or token_usage.get("prompt_tokens", 0)
    output_tokens = usage_meta.get("output_tokens") or token_usage.get("completion_tokens", 0)
    total_tokens = usage_meta.get("total_tokens") or token_usage.get(
        "total_tokens", input_tokens + output_tokens
    )

    out_details = (
        usage_meta.get("output_token_details", {})
        or token_usage.get("completion_tokens_details", {})
        or {}
    )
    in_details = (
        usage_meta.get("input_token_details", {})
        or token_usage.get("prompt_tokens_details", {})
        or {}
    )

    reasoning_tokens = out_details.get("reasoning") or out_details.get("reasoning_tokens") or 0
    cached_tokens = in_details.get("cache_read") or in_details.get("cached_tokens") or 0

    openai_ms = headers.get("openai-processing-ms")
    if token_usage.get("total_time") is not None:
        total_time_s = float(token_usage["total_time"])
    elif openai_ms is not None:
        total_time_s = float(openai_ms) / 1000.0
    elif elapsed_s is not None:
        total_time_s = round(elapsed_s, 3)
    else:
        total_time_s = None

    entry = {
        "step": step,
        "provider": resp_meta.get("model_provider", "unknown"),
        "model": resp_meta.get("model_name", "unknown"),
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "total_tokens": int(total_tokens),
        "reasoning_effort": str(resp_meta.get("reasoning_effort", "N/A")),
        "reasoning_tokens": int(reasoning_tokens),
        "cached_tokens": int(cached_tokens),
        "total_time_s": total_time_s,
        "finish_reason": str(resp_meta.get("finish_reason", "N/A")),
    }

    logger.info("llm_usage", extra={"extra_data": entry})
    return entry


def summarize_usage(entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate token totals across multiple LLM invocations in a request."""
    by_model: dict[str, dict[str, int]] = {}
    total_in = total_out = total_all = 0

    for item in entries:
        key = f"{item['provider']}:{item['model']}"
        if key not in by_model:
            by_model[key] = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        by_model[key]["calls"] += 1
        by_model[key]["input_tokens"] += item["input_tokens"]
        by_model[key]["output_tokens"] += item["output_tokens"]
        by_model[key]["total_tokens"] += item["total_tokens"]

        total_in += item["input_tokens"]
        total_out += item["output_tokens"]
        total_all += item["total_tokens"]

    return {
        "calls": len(entries),
        "input_tokens": total_in,
        "output_tokens": total_out,
        "total_tokens": total_all,
        "by_model": by_model,
    }
