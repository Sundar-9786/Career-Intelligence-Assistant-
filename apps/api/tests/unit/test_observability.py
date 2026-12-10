from types import SimpleNamespace

from app.services.observability import extract_usage_entry, summarize_usage


def test_extract_usage_entry_groq_format():
    resp = SimpleNamespace(
        response_metadata={
            "model_provider": "groq",
            "model_name": "qwen/qwen3.8-27b",
            "reasoning_effort": "none",
            "finish_reason": "stop",
            "token_usage": {
                "prompt_tokens": 2138,
                "completion_tokens": 1700,
                "total_tokens": 3838,
                "total_time": 3.65,
            },
        },
        usage_metadata={},
    )

    entry = extract_usage_entry("extract_qwen", resp)

    assert entry["provider"] == "groq"
    assert entry["model"] == "qwen/qwen3.8-27b"
    assert entry["input_tokens"] == 2138
    assert entry["output_tokens"] == 1700
    assert entry["total_tokens"] == 3838
    assert entry["reasoning_effort"] == "none"
    assert entry["total_time_s"] == 3.65


def test_extract_usage_entry_openai_with_headers_and_totals():
    resp = SimpleNamespace(
        response_metadata={
            "model_provider": "openai",
            "model_name": "gpt-4o-mini",
            "finish_reason": "stop",
            "headers": {"openai-processing-ms": "1250"},
        },
        usage_metadata={
            "input_tokens": 500,
            "output_tokens": 120,
            "total_tokens": 620,
            "input_token_details": {"cache_read": 400},
            "output_token_details": {"reasoning": 20},
        },
    )

    entry = extract_usage_entry("answer_question", resp)
    assert entry["total_time_s"] == 1.25
    assert entry["cached_tokens"] == 400
    assert entry["reasoning_tokens"] == 20

    summary = summarize_usage([entry, entry])
    assert summary["calls"] == 2
    assert summary["input_tokens"] == 1000
    assert summary["output_tokens"] == 240
    assert summary["total_tokens"] == 1240
    assert summary["by_model"]["openai:gpt-4o-mini"]["calls"] == 2
