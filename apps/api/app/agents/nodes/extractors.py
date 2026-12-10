import json
import time
from typing import Any

from langchain_core.messages import HumanMessage

from app.agents.prompts.templates import QWEN_EXTRACTION_PROMPT
from app.agents.state import CareerState
from app.core.config import Settings
from app.services.document_parser import (
    extract_markdown_with_links,
    render_pdf_pages_as_data_urls,
)
from app.services.observability import extract_usage_entry


def extract_pymupdf(state: CareerState) -> dict[str, Any]:
    """Parallel Node 1: Extract full Markdown with PyMuPDF4LLMLoader + PDF hyperlinks."""
    resume_md = extract_markdown_with_links(state["resume_path"])
    return {"resume_markdown": resume_md}


def make_extract_qwen_node(qwen_llm: Any, settings: Settings):
    """Build Parallel Node 2 using Qwen vision model over rendered PDF page PNGs."""

    def extract_qwen(state: CareerState) -> dict[str, Any]:
        data_urls = render_pdf_pages_as_data_urls(
            state["resume_path"],
            dpi=settings.pdf_render_dpi,
            max_pages=settings.max_vision_pages,
        )
        content_blocks: list[dict[str, Any]] = [{"type": "text", "text": QWEN_EXTRACTION_PROMPT}]
        for url in data_urls:
            content_blocks.append({"type": "image_url", "image_url": {"url": url}})

        t0 = time.perf_counter()
        response = qwen_llm.invoke([HumanMessage(content=content_blocks)])
        elapsed = time.perf_counter() - t0

        usage = extract_usage_entry("extract_qwen", response, elapsed_s=elapsed)
        parsed_json = json.loads(response.content)
        return {"resume_qwen_json": parsed_json, "usage_entries": [usage]}

    return extract_qwen
