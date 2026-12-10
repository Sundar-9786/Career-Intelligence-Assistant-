from datetime import datetime, timezone
import json
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
import pymupdf
import pytest

from app.agents.graph import build_career_graph
from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.dependencies.services import get_conversation_service, get_resume_service
from app.main import create_app
from app.schemas.analysis import JobFitAnalysis, RouteDecision
from app.services.conversation_service import ConversationService
from app.services.resume_service import ResumeService


class InMemoryResumeRepo:
    def __init__(self):
        self.rows: dict[str, dict] = {}

    def create(self, user_id, file_name, resume_markdown, resume_qwen_json):
        rid = str(uuid.uuid4())
        row = {
            "id": rid,
            "user_id": user_id,
            "file_name": file_name,
            "resume_markdown": resume_markdown,
            "resume_qwen_json": resume_qwen_json,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.rows[rid] = row
        return row

    def list_by_user(self, user_id):
        return [r for r in self.rows.values() if r["user_id"] == user_id]

    def get_by_id(self, resume_id):
        if resume_id not in self.rows:
            raise NotFoundError(f"Resume '{resume_id}' not found.")
        return self.rows[resume_id]


class InMemoryConversationRepo:
    def __init__(self, resume_repo: InMemoryResumeRepo):
        self.resume_repo = resume_repo
        self.conversations: dict[str, dict] = {}
        self.jobs: dict[str, list[dict]] = {}
        self.analyses: dict[str, list[dict]] = {}
        self.messages: dict[str, list[dict]] = {}

    def create_conversation(self, user_id, resume_id, title, job_postings):
        cid = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        conv = {
            "id": cid,
            "user_id": user_id,
            "resume_id": resume_id,
            "title": title,
            "created_at": now,
            "updated_at": now,
        }
        self.conversations[cid] = conv
        job_rows = [
            {
                "id": str(uuid.uuid4()),
                "conversation_id": cid,
                "job_number": idx,
                "job_label": f"Job #{idx}",
                "title": None,
                "raw_text": jd.strip(),
                "created_at": now,
            }
            for idx, jd in enumerate(job_postings, start=1)
        ]
        self.jobs[cid] = job_rows
        self.analyses[cid] = []
        self.messages[cid] = []
        return {"conversation": conv, "job_postings": job_rows}

    def list_by_user(self, user_id):
        return [c for c in self.conversations.values() if c["user_id"] == user_id]

    def get_detail(self, conversation_id):
        if conversation_id not in self.conversations:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
        conv = self.conversations[conversation_id]
        resume = self.resume_repo.rows.get(conv["resume_id"])
        return {
            "conversation": conv,
            "resume": resume,
            "job_postings": self.jobs[conversation_id],
            "job_analyses": self.analyses[conversation_id],
            "messages": self.messages[conversation_id],
        }

    def update_conversation(self, conversation_id, resume_id=None, title=None):
        if conversation_id not in self.conversations:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
        conv = self.conversations[conversation_id]
        if resume_id is not None:
            conv["resume_id"] = resume_id
            self.analyses[conversation_id] = []
        if title is not None:
            conv["title"] = title
        return conv

    def replace_job_postings(self, conversation_id, job_postings):
        if conversation_id not in self.conversations:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
        now = datetime.now(timezone.utc).isoformat()
        job_rows = [
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conversation_id,
                "job_number": idx,
                "job_label": f"Job #{idx}",
                "title": None,
                "raw_text": jd.strip(),
                "created_at": now,
            }
            for idx, jd in enumerate(job_postings, start=1)
        ]
        self.jobs[conversation_id] = job_rows
        self.analyses[conversation_id] = []
        return job_rows

    def upsert_job_analyses(self, conversation_id, job_rows, analyses):
        self.analyses[conversation_id] = analyses

    def add_message(self, conversation_id, role, content, metadata=None):
        msg = {
            "id": str(uuid.uuid4()),
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.messages[conversation_id].append(msg)
        return msg

    def delete_conversation(self, conversation_id):
        if conversation_id not in self.conversations:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
        del self.conversations[conversation_id]


class FakeQwenLLM:
    def invoke(self, _messages):
        payload = {"candidate": {"name": "Test User"}, "skills": {"all_skills": ["Python", "FastAPI"]}}
        return SimpleNamespace(
            content=json.dumps(payload),
            response_metadata={
                "model_provider": "groq",
                "model_name": "qwen/qwen3.8-27b",
                "reasoning_effort": "none",
                "finish_reason": "stop",
                "token_usage": {"prompt_tokens": 500, "completion_tokens": 100, "total_tokens": 600, "total_time": 0.4},
            },
            usage_metadata={},
        )


class FakeMainLLM:
    def with_structured_output(self, schema_cls, **_kwargs):
        class _Runnable:
            def invoke(self_inner, messages):
                text = str(messages[-1].content).lower()
                raw = AIMessage(
                    content="",
                    response_metadata={"model_provider": "openai", "model_name": "mock-gpt", "finish_reason": "stop"},
                    usage_metadata={"input_tokens": 50, "output_tokens": 10, "total_tokens": 60},
                )
                if schema_cls is RouteDecision:
                    return {"raw": raw, "parsed": RouteDecision(run_job_analysis=("score" in text)), "parsing_error": None}
                return {
                    "raw": raw,
                    "parsed": JobFitAnalysis(
                        job_label="Job #1",
                        role_title="AI Engineer",
                        fit_score=90,
                        matching_skills=["Python"],
                        missing_skills=["Docker"],
                        experience_alignment="Strong match.",
                        interview_focus_areas=["APIs"],
                    ),
                    "parsing_error": None,
                }

        return _Runnable()

    def invoke(self, _messages):
        return AIMessage(
            content="You match Python well; consider adding Docker.",
            response_metadata={"model_provider": "openai", "model_name": "mock-gpt", "finish_reason": "stop"},
            usage_metadata={"input_tokens": 300, "output_tokens": 40, "total_tokens": 340},
        )


class FakeTitleLLM:
    def invoke(self, _messages):
        return AIMessage(
            content="AI Engineer Resume Review",
            response_metadata={"model_provider": "groq", "model_name": "openai/gpt-oss-120b", "finish_reason": "stop"},
            usage_metadata={"input_tokens": 40, "output_tokens": 6, "total_tokens": 46},
        )


@pytest.fixture
def api_client():
    app = create_app()
    resume_repo = InMemoryResumeRepo()
    conv_repo = InMemoryConversationRepo(resume_repo)
    settings = Settings()
    graph = build_career_graph(main_llm=FakeMainLLM(), qwen_llm=FakeQwenLLM(), settings=settings)

    resume_service = ResumeService(repo=resume_repo, qwen_llm=FakeQwenLLM(), settings=settings)
    conv_service = ConversationService(
        conv_repo=conv_repo,
        resume_repo=resume_repo,
        graph=graph,
        title_llm=FakeTitleLLM(),
    )

    app.dependency_overrides[get_resume_service] = lambda: resume_service
    app.dependency_overrides[get_conversation_service] = lambda: conv_service
    return TestClient(app)


def _build_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Test User - Python & FastAPI Engineer - GitHub")
    data = doc.tobytes()
    doc.close()
    return data


def test_health_and_root(api_client):
    root_res = api_client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["docs"] == "/docs"
    assert "X-Request-ID" in root_res.headers

    health_res = api_client.get("/api/v1/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "ok"}


def test_resume_upload_validation_and_end_to_end_chat(api_client):
    # Reject non-PDF upload
    bad_res = api_client.post(
        "/api/v1/resumes/upload",
        data={"user_id": "u1"},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_res.status_code == 400

    # Valid PDF upload
    upload_res = api_client.post(
        "/api/v1/resumes/upload",
        data={"user_id": "u1"},
        files={"file": ("resume.pdf", _build_pdf_bytes(), "application/pdf")},
    )
    assert upload_res.status_code == 201
    resume = upload_res.json()
    assert resume["file_name"] == "resume.pdf"
    assert resume["extraction_usage"]["provider"] == "groq"

    # Create conversation
    conv_res = api_client.post(
        "/api/v1/conversations",
        json={
            "user_id": "u1",
            "resume_id": resume["id"],
            "title": "Backend Role Search",
            "job_postings": ["Looking for Python, FastAPI, Docker"],
        },
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["conversation"]["id"]

    # Turn 1: Normal Q&A (analyze_jobs does NOT run)
    turn1 = api_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"user_id": "u1", "message": "What skills am I missing for Job #1?"},
    )
    assert turn1.status_code == 200
    assert turn1.json()["ran_job_analysis"] is False
    assert turn1.json()["totals"]["calls"] == 2
    assert turn1.json()["totals"]["total_tokens"] == 400

    # Turn 2: Scoring requested (analyze_jobs triggers on-demand)
    turn2 = api_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"user_id": "u1", "message": "Score and compare my fit for all jobs"},
    )
    assert turn2.status_code == 200
    assert turn2.json()["ran_job_analysis"] is True
    assert turn2.json()["job_analyses"][0]["fit_score"] == 90

    # Reload full conversation detail (persisted messages + analyses)
    detail = api_client.get(f"/api/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 4
    assert len(detail.json()["job_analyses"]) == 1

    # Delete conversation -> subsequent GET returns 404
    del_res = api_client.delete(f"/api/v1/conversations/{conv_id}")
    assert del_res.status_code == 204
    assert api_client.get(f"/api/v1/conversations/{conv_id}").status_code == 404


def test_optional_jobs_auto_title_and_mid_chat_context_updates(api_client):
    r1 = api_client.post(
        "/api/v1/resumes/upload",
        data={"user_id": "u2"},
        files={"file": ("v1.pdf", _build_pdf_bytes(), "application/pdf")},
    ).json()
    r2 = api_client.post(
        "/api/v1/resumes/upload",
        data={"user_id": "u2"},
        files={"file": ("v2.pdf", _build_pdf_bytes(), "application/pdf")},
    ).json()

    # Create conversation with NO title and NO job postings
    conv_res = api_client.post(
        "/api/v1/conversations",
        json={"user_id": "u2", "resume_id": r1["id"]},
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["conversation"]["id"]
    assert conv_res.json()["conversation"]["title"] == "New Chat"

    # Turn 1: Resume-only chat auto-generates title via FakeTitleLLM
    turn1 = api_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"user_id": "u2", "message": "Help me improve my resume bullets"},
    )
    assert turn1.status_code == 200
    assert turn1.json()["conversation_title"] == "AI Engineer Resume Review"
    assert turn1.json()["ran_job_analysis"] is False

    # Add job postings mid-chat & run on-demand scoring
    jobs_res = api_client.put(
        f"/api/v1/conversations/{conv_id}/jobs",
        json={"job_postings": ["Senior AI Engineer with Python and Docker"]},
    )
    assert jobs_res.status_code == 200
    assert len(jobs_res.json()) == 1

    turn2 = api_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"user_id": "u2", "message": "Score my fit for Job #1"},
    )
    assert turn2.status_code == 200
    assert turn2.json()["ran_job_analysis"] is True

    # Swap resume mid-chat -> clears stale job_analyses while keeping messages
    patch_res = api_client.patch(
        f"/api/v1/conversations/{conv_id}",
        json={"resume_id": r2["id"]},
    )
    assert patch_res.status_code == 200
    detail = api_client.get(f"/api/v1/conversations/{conv_id}").json()
    assert detail["resume_file_name"] == "v2.pdf"
    assert detail["job_analyses"] == []
    assert len(detail["messages"]) == 4
