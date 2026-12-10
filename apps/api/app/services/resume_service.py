from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import time
from typing import Any

from langchain_core.messages import HumanMessage

from app.agents.prompts.templates import QWEN_EXTRACTION_PROMPT
from app.core.config import Settings
from app.core.exceptions import BadRequestError
from app.repositories.resume_repo import ResumeRepository
from app.services.document_parser import (
    extract_markdown_with_links,
    render_pdf_pages_as_data_urls,
)
from app.services.observability import extract_usage_entry


class ResumeService:
    """Business logic for resume PDF upload, dual extraction, and retrieval."""

    def __init__(
        self,
        repo: ResumeRepository,
        qwen_llm: Any,
        settings: Settings,
    ) -> None:
        self._repo = repo
        self._qwen_llm = qwen_llm
        self._settings = settings

    def _extract_with_qwen(self, pdf_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
        data_urls = render_pdf_pages_as_data_urls(
            pdf_path,
            dpi=self._settings.pdf_render_dpi,
            max_pages=self._settings.max_vision_pages,
        )
        content_blocks: list[dict[str, Any]] = [{"type": "text", "text": QWEN_EXTRACTION_PROMPT}]
        for url in data_urls:
            content_blocks.append({"type": "image_url", "image_url": {"url": url}})

        t0 = time.perf_counter()
        response = self._qwen_llm.invoke([HumanMessage(content=content_blocks)])
        elapsed = time.perf_counter() - t0

        usage = extract_usage_entry("extract_qwen", response, elapsed_s=elapsed)
        return json.loads(response.content), usage

    def upload_and_parse(
        self,
        user_id: str,
        file_name: str,
        pdf_bytes: bytes,
    ) -> dict[str, Any]:
        """Validate PDF bytes, run PyMuPDF4LLM + Qwen in parallel, and persist."""
        if not file_name.lower().endswith(".pdf"):
            raise BadRequestError("Only PDF resume uploads are supported.")
        if not pdf_bytes:
            raise BadRequestError("Uploaded PDF file is empty.")

        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(pdf_bytes)
                tmp_path = Path(tmp.name)

            with ThreadPoolExecutor(max_workers=2) as pool:
                md_future = pool.submit(extract_markdown_with_links, tmp_path)
                qwen_future = pool.submit(self._extract_with_qwen, tmp_path)
                resume_markdown = md_future.result()
                resume_qwen_json, usage = qwen_future.result()
        finally:
            if tmp_path and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

        saved = self._repo.create(
            user_id=user_id,
            file_name=file_name,
            resume_markdown=resume_markdown,
            resume_qwen_json=resume_qwen_json,
        )
        saved["extraction_usage"] = usage
        return saved

    def list_by_user(self, user_id: str) -> list[dict[str, Any]]:
        return self._repo.list_by_user(user_id)

    def get_by_id(self, resume_id: str) -> dict[str, Any]:
        return self._repo.get_by_id(resume_id)
