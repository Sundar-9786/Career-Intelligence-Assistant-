# Career Intelligence Assistant — Project Structure & Flows

A full-stack AI career workspace built as a monorepo with **Next.js (App Router, static export)** for the frontend, **FastAPI + LangGraph** for the backend agent orchestration, **OpenAI + Groq** for LLMs/Vision, and **Supabase PostgreSQL** for persistence.

---

## 1. Repository Folder Structure

```text
Career_Intelligence_Assistant/
├── .github/
│   └── workflows/
│       └── ci-cd.yml                  # CI tests + Cloud Run & Firebase Hosting auto-deploy
├── .firebaserc                        # Default Firebase project (`career-intelligence-assistant`)
├── .gitignore                         # Excludes .env, .venv, node_modules, .next, out, caches
├── firebase.json                      # Firebase Hosting config serving `apps/web/out`
├── PROJECT_STRUCTURE.md               # This architecture, file inventory, and flow guide
├── README.md                          # Project overview (reserved for final documentation)
│
├── supabase/
│   └── migrations/
│       ├── 001_initial_schema.sql     # 5 tables, indexes, FK cascades, and updated_at trigger
│       └── 002_enable_rls.sql         # Enables RLS on all 5 tables & pins trigger search_path
│
└── apps/
    ├── api/                           # FastAPI + LangGraph Backend (Cloud Run ready)
    │   ├── .dockerignore
    │   ├── .env.example
    │   ├── Dockerfile                 # Python 3.13-slim + uv non-root container on port 8080
    │   ├── pyproject.toml             # Backend dependencies & pytest/httpx dev group
    │   ├── uv.lock
    │   ├── app/
    │   │   ├── main.py                # FastAPI factory, CORS, X-Request-ID middleware, lifespan
    │   │   ├── core/
    │   │   │   ├── config.py          # Pydantic Settings (env loading, models, DPI, CORS)
    │   │   │   ├── exceptions.py      # AppError, NotFoundError, BadRequestError, ExternalServiceError
    │   │   │   └── logging.py         # Structured JSON logging with request_id ContextVar
    │   │   ├── dependencies/
    │   │   │   └── services.py        # Cached graph & DI factories for Resume/Conversation services
    │   │   ├── api/
    │   │   │   └── v1/
    │   │   │       ├── router.py      # Combines v1 endpoint routers
    │   │   │       └── endpoints/
    │   │   │           ├── health.py          # GET /api/v1/health
    │   │   │           ├── resumes.py         # POST /upload, GET "", GET /{resume_id}
    │   │   │           ├── conversations.py   # CRUD + PATCH rename/resume + PUT /jobs
    │   │   │           └── chat.py            # POST /api/v1/conversations/{id}/messages
    │   │   ├── schemas/
    │   │   │   ├── analysis.py        # JobFitAnalysis & RouteDecision structured outputs
    │   │   │   ├── chat.py            # ChatMessageRequest, UsageEntry, ChatTurnResponse
    │   │   │   ├── conversation.py    # Conversation create/update/detail & JobPosting schemas
    │   │   │   └── resume.py          # ResumeSummary & ResumeResponse schemas
    │   │   ├── agents/
    │   │   │   ├── state.py           # CareerState (extends LangGraph MessagesState)
    │   │   │   ├── graph.py           # build_career_graph + OpenAI/Groq LLM factories
    │   │   │   ├── prompts/
    │   │   │   │   └── templates.py   # QWEN_EXTRACTION_PROMPT & QA Markdown prompt builders
    │   │   │   └── nodes/
    │   │   │       ├── extractors.py  # extract_pymupdf & make_extract_qwen_node
    │   │   │       ├── router.py      # route_start, route_intent, decide_analysis_or_qa
    │   │   │       ├── job_analyzer.py# make_analyze_jobs_node (per-job structured scoring)
    │   │   │       └── qa_assistant.py# make_answer_question_node (grounded Markdown Q&A)
    │   │   ├── services/
    │   │   │   ├── document_parser.py # PyMuPDF4LLMLoader + PDF hyperlink injection + PNG render
    │   │   │   ├── observability.py   # extract_usage_entry & summarize_usage telemetry
    │   │   │   ├── resume_service.py  # Parallel PDF parsing + saving via ResumeRepository
    │   │   │   └── conversation_service.py # Chat turns, auto-titling, context swaps
    │   │   └── repositories/
    │   │       ├── supabase_client.py # Cached Supabase Client factory
    │   │       ├── resume_repo.py     # public.resumes queries
    │   │       └── conversation_repo.py # conversations, job_postings, job_analyses, messages
    │   └── tests/
    │       ├── conftest.py            # Adds apps/api to sys.path
    │       ├── unit/
    │       │   ├── test_document_parser.py  # Hyperlink wrapping & PDF page PNG rendering
    │       │   ├── test_graph_routing.py    # Skip extraction, on-demand scoring, 0-job mode
    │       │   └── test_observability.py    # Groq/OpenAI usage extraction & aggregation
    │       └── integration/
    │           └── test_api.py        # End-to-end FastAPI TestClient flows with in-memory repos
    │
    └── web/                           # Next.js 15 Frontend (Static Export for Firebase Hosting)
        ├── .env.example               # NEXT_PUBLIC_API_URL
        ├── next.config.ts             # output: "export", images.unoptimized: true
        ├── package.json               # Next, React, Tailwind v4, React Query, Recharts, Markdown
        ├── tsconfig.json
        └── src/
            ├── app/
            │   ├── globals.css        # Theme CSS variables, scrollbars, .prose-chat Markdown CSS
            │   ├── layout.tsx         # Root HTML shell with QueryProvider & MotionProvider
            │   ├── not-found.tsx      # 404 fallback page
            │   └── page.tsx           # Main workspace page (?id= query routing)
            ├── providers/
            │   ├── query-provider.tsx # TanStack QueryClientProvider (30s staleTime)
            │   └── motion-provider.tsx# Framer Motion reduced-motion config
            ├── types/
            │   └── career.ts          # TypeScript interfaces mirroring backend Pydantic schemas
            ├── lib/
            │   ├── api/
            │   │   └── client.ts      # fetch wrapper (`careerApi`) targeting FastAPI /api/v1
            │   └── validations/
            │       └── career.ts      # Zod schemas (jobPostingsSchema, chatMessageSchema)
            ├── hooks/
            │   └── use-career-queries.ts # React Query queries & mutations + cache invalidation
            ├── components/
            │   └── layout/
            │       └── conversation-sidebar.tsx # Resizable/collapsible sidebar, profile, inline rename
            └── features/
                ├── resumes/
                │   └── resume-picker.tsx        # PDF upload/reuse picker + ResumeSelectorModal
                ├── chat/
                │   └── chat-workspace.tsx       # Direct chat UI, Turn 1 creation, Markdown render
                └── analyses/
                    └── insights-panel.tsx       # Right panel: Fit Analyses chart/cards + Job editor
```

*(Note: Root also holds legacy/planning files outside the app runtime such as `test.ipynb`, `backend_ideas/`, `data/`, and the root `pyproject.toml`/`uv.lock`.)*

---

## 2. Detailed File Use Cases

### A. Database Layer (`supabase/migrations/`)

| File | Use Case |
| :--- | :--- |
| `001_initial_schema.sql` | Creates the 5 PostgreSQL tables (`resumes`, `conversations`, `job_postings`, `job_analyses`, `messages`), composite indexes for fast per-user/per-conversation reads, foreign-key `ON DELETE CASCADE` / `ON DELETE SET NULL` rules, and the `trg_messages_touch_conversation` trigger that bumps `conversations.updated_at` whenever a message is inserted. |
| `002_enable_rls.sql` | Enables Row Level Security on all 5 `public` tables (blocking public `anon`/`sb_publishable_` access while FastAPI uses `service_role`/`sb_secret_` server-side) and pins `SET search_path = ''` on `public.touch_conversation_updated_at`. |

---

### B. Backend Core, Config & Entry (`apps/api/app/`)

| File | Use Case |
| :--- | :--- |
| `main.py` | Creates the FastAPI app (`create_app()`), configures CORS (`cors_origins` + `cors_origin_regex`), attaches `X-Request-ID` per request via middleware, maps `AppError` exceptions to JSON responses, mounts `api_router` under `/api/v1`, and serves `/` service metadata. |
| `core/config.py` | Pydantic `Settings` class loading `.env` safely across local and container directory depths (`_ENV_FILES`). Holds OpenAI (`gpt-4o-mini`), Groq vision (`qwen/qwen3.8-27b`) and title (`openai/gpt-oss-120b`) models, Supabase credentials, `pdf_render_dpi=200`, `max_vision_pages=3`, and CORS origins (localhost + Firebase Hosting domains). |
| `core/exceptions.py` | Domain exceptions (`AppError` base, `NotFoundError` 404, `BadRequestError` 400, `ExternalServiceError` 502) handled centrally in `main.py`. |
| `core/logging.py` | `JsonLogFormatter` emitting structured Cloud Run-compatible JSON logs enriched with the active `request_id_ctx`. |
| `dependencies/services.py` | FastAPI dependency injection providers (`get_compiled_graph`, `get_resume_service`, `get_conversation_service`) wiring repositories, settings, and LLMs. |

---

### C. HTTP API Layer (`apps/api/app/api/v1/`)

| File | Use Case |
| :--- | :--- |
| `router.py` | Registers `health`, `resumes`, `conversations`, and `chat` routers into `api_router`. |
| `endpoints/health.py` | `GET /api/v1/health` liveness/readiness endpoint (`{"status": "ok"}`) used by Cloud Run and the frontend status dot. |
| `endpoints/resumes.py` | Handles `POST /api/v1/resumes/upload` (multipart PDF upload), `GET /api/v1/resumes?user_id=...` (list saved resumes), and `GET /api/v1/resumes/{resume_id}` (fetch full parsed resume). |
| `endpoints/conversations.py` | Handles `POST /api/v1/conversations` (start chat with resume + optional jobs), `GET /api/v1/conversations`, `GET /api/v1/conversations/{id}`, `PATCH /api/v1/conversations/{id}` (swap resume or rename title), `PUT /api/v1/conversations/{id}/jobs` (add/edit/remove job postings), and `DELETE /api/v1/conversations/{id}`. |
| `endpoints/chat.py` | Handles `POST /api/v1/conversations/{id}/messages`, executing a conversational turn and returning the AI reply, analyses, updated title, and token telemetry. |

---

### D. Pydantic Schemas (`apps/api/app/schemas/`)

| File | Use Case |
| :--- | :--- |
| `resume.py` | `ResumeSummary` (metadata list item) and `ResumeResponse` (includes `resume_markdown`, `resume_qwen_json`, and `extraction_usage`). |
| `conversation.py` | `ConversationCreateRequest` (`title` defaults to `"New Chat"`, `job_postings` optional 0–10), `ConversationUpdateRequest`, `JobPostingsReplaceRequest`, `ConversationSummary`, `ConversationDetailResponse`, `JobPostingResponse`, and `MessageItem`. |
| `analysis.py` | Structured LLM output schemas: `JobFitAnalysis` (`job_label`, `role_title`, `fit_score` 0–100, `matching_skills`, `missing_skills`, `experience_alignment`, `interview_focus_areas`) and `RouteDecision` (`run_job_analysis: bool`). |
| `chat.py` | `ChatMessageRequest`, `UsageEntry` (per-LLM-call tokens, reasoning tokens, cached tokens, timing), and `ChatTurnResponse`. |

---

### E. LangGraph Agent Layer (`apps/api/app/agents/`)

| File | Use Case |
| :--- | :--- |
| `state.py` | `CareerState` inheriting LangGraph `MessagesState` with `resume_path`, `resume_markdown`, `resume_qwen_json`, `job_postings`, `job_analyses`, `run_job_analysis`, and `usage_entries` (using `operator.add` reducer). |
| `graph.py` | Compiles `StateGraph(CareerState)` (`build_career_graph`) and constructs `ChatOpenAI` (`get_main_llm`), Groq Qwen Vision (`get_qwen_llm`), and Groq Title LLM (`get_title_llm`). |
| `prompts/templates.py` | Stores `QWEN_EXTRACTION_PROMPT`, `build_full_resume_context()` (combines full Markdown + Qwen JSON without trimming), and `build_qa_system_prompt()` (resume-only or job-grounded prompt with GFM formatting rules). |
| `nodes/extractors.py` | Graph fallback nodes `extract_pymupdf` and `make_extract_qwen_node` (used if pre-extracted fields are absent in `CareerState`). |
| `nodes/router.py` | `route_start` skips extraction when resume data is already loaded; `make_route_intent_node` uses structured output to decide if on-demand scoring was requested (bypassing LLM routing when `job_postings` is empty or `job_analyses` already exist); `decide_analysis_or_qa` picks `"analyze_jobs"` vs. `"answer_question"`. |
| `nodes/job_analyzer.py` | `make_analyze_jobs_node` iterates over `job_postings` and calls `structured_analyzer` (`JobFitAnalysis`) per posting, recording usage telemetry per job. |
| `nodes/qa_assistant.py` | `make_answer_question_node` builds the grounded system prompt and invokes the main OpenAI chat model across the full message history. |

---

### F. Services & Repositories (`apps/api/app/services/` & `repositories/`)

| File | Use Case |
| :--- | :--- |
| `services/document_parser.py` | Deterministic PDF extraction: loads text via `PyMuPDF4LLMLoader(mode="single")`, extracts URI annotations via `pymupdf` (`extract_pdf_links`), injects inline Markdown links or appends `### Extracted Hyperlinks`, and renders up to `max_pages` PNG data URLs at `dpi=200`. |
| `services/observability.py` | Normalizes token, reasoning, cached-token, and timing metadata across Groq and OpenAI responses (`extract_usage_entry`) and sums per-model/grand totals (`summarize_usage`). |
| `services/resume_service.py` | Validates uploaded PDFs, writes a temporary file cleaned up in `finally`, executes `extract_markdown_with_links` and `_extract_with_qwen` in parallel via `ThreadPoolExecutor(max_workers=2)`, and saves to Supabase. |
| `services/conversation_service.py` | Orchestrates conversation creation/updates, loads DB context into `CareerState`, invokes the compiled graph, persists newly computed `job_analyses`, runs `_generate_title()` on Turn 1 (3–5 word noun-phrase via `openai/gpt-oss-120b`), and saves user/assistant messages with usage metadata. |
| `repositories/supabase_client.py` | Returns cached Supabase `Client` from configured URL/key. |
| `repositories/resume_repo.py` | CRUD for `public.resumes` (`create`, `list_by_user`, `get_by_id`). |
| `repositories/conversation_repo.py` | Persistence for `conversations`, `job_postings`, `job_analyses`, and `messages`, including clearing stale `job_analyses` on resume swap or job replacement. |

---

### G. Backend Tests & Container (`apps/api/tests/`, `Dockerfile`, `pyproject.toml`)

| File | Use Case |
| :--- | :--- |
| `Dockerfile` | Builds a slim Python 3.13 container using `uv sync --no-dev`, runs as non-root `appuser`, exposes `8080`, and launches `uvicorn`. |
| `pyproject.toml` | Declares runtime dependencies (FastAPI, LangGraph, LangChain OpenAI/Groq/PyMuPDF4LLM, Supabase) and test tools (`pytest`, `httpx`). |
| `tests/conftest.py` | Ensures `apps/api` is importable during `pytest` runs. |
| `tests/unit/test_document_parser.py` | Verifies inline/fallback hyperlink insertion, no double-wrapping, and multi-page PNG rendering cap. |
| `tests/unit/test_graph_routing.py` | Tests conditional extraction skip, router skipping analysis during Q&A, on-demand `analyze_jobs`, and 0-job conversations. |
| `tests/unit/test_observability.py` | Tests metadata extraction for Groq (`token_usage.total_time`) and OpenAI (`headers.openai-processing-ms`, cache/reasoning tokens). |
| `tests/integration/test_api.py` | Exercises FastAPI routes end-to-end with in-memory repositories and fake LLMs (upload validation, chat turn, 0-job flow, Turn 1 auto-title, `PUT /jobs`, `PATCH` resume swap). |

---

### H. Frontend Application (`apps/web/src/`)

| File | Use Case |
| :--- | :--- |
| `next.config.ts` | Enables `output: "export"` for static hosting (Mode 1 on Firebase Hosting) with unoptimized images. |
| `app/layout.tsx` & `globals.css` | Loads `QueryProvider` + `MotionProvider`, dark theme variables, scrollbars, and `.prose-chat` GitHub-Flavored Markdown styling (headings, tables, lists, blockquotes, code). |
| `app/page.tsx` & `not-found.tsx` | Reads `?id=` from search params, displays `ConversationSidebar` alongside `ChatWorkspace` (same unified direct-chat component for both `/` new chats and `/?id=...` saved chats), and connects rename/delete callbacks. |
| `providers/query-provider.tsx` & `motion-provider.tsx` | Configures TanStack Query defaults and Framer Motion `reducedMotion="user"`. |
| `types/career.ts` | TypeScript interfaces matching backend responses (`ResumeResponse`, `ConversationDetail`, `JobFitAnalysis`, `ChatTurnResponse`, `UsageEntry`). |
| `lib/api/client.ts` | `careerApi` HTTP client calling FastAPI `/api/v1` endpoints based on `NEXT_PUBLIC_API_URL`. |
| `lib/validations/career.ts` | Zod validation rules for optional job postings (`jobPostingsSchema`) and chat input (`chatMessageSchema`). |
| `hooks/use-career-queries.ts` | React Query hooks (`useHealthQuery`, `useResumesQuery`, `useUploadResumeMutation`, `useConversationsQuery`, `useConversationDetailQuery`, `useCreateConversationMutation`, `useUpdateConversationMutation`, `useReplaceJobsMutation`, `useRenameConversationMutation`, `useDeleteConversationMutation`, `useSendMessageMutation`). |
| `components/layout/conversation-sidebar.tsx` | Drag-resizable (`220px–520px`, persisted in `localStorage`) and collapsible left sidebar with active profile input, `+ New Chat`, inline pencil rename, and delete button. |
| `features/resumes/resume-picker.tsx` | Exports `ResumePicker` (upload new PDF or select saved resume, shows extraction token badge) and `ResumeSelectorModal` (change/upload resume before or mid-conversation). |
| `features/chat/chat-workspace.tsx` | Main chat window: enforces attaching a resume before chatting, shows tailored starter prompts (resume-only vs. job-comparison), auto-creates the conversation on Turn 1, renders Markdown + GFM tables with `.prose-chat`, and displays token usage footer. |
| `features/analyses/insights-panel.tsx` | Collapsible right panel with two tabs: **Fit Analyses** (Recharts `BarChart` + per-job skill/gap/interview cards) and **Job Postings** (add/edit/remove 0–10 optional job descriptions, live before Turn 1 or saved via `PUT /jobs`). |

---

## 3. End-to-End Application & Data Flows

### Flow 1 — Resume Upload & Dual Extraction (Parsed Once, Reused Everywhere)

```mermaid
flowchart LR
    U["User Uploads PDF"] --> FE["ResumePicker (apps/web)"]
    FE -->|"POST /api/v1/resumes/upload"| API["ResumeService.upload_and_parse"]
    API -->|"Thread 1"| PY["PyMuPDF4LLMLoader + PDF URI Links -> Markdown"]
    API -->|"Thread 2"| QW["200 DPI PNGs (<=3 pages) -> Groq qwen/qwen3.8-27b -> JSON"]
    PY --> DB[("Supabase: public.resumes")]
    QW --> DB
    DB -->|"resume_id + extraction_usage"| FE
```

1. Uploading a PDF triggers `POST /api/v1/resumes/upload`.
2. `ResumeService` validates `.pdf` extension and non-empty bytes, writes a temporary PDF, and runs `extract_markdown_with_links` alongside `_extract_with_qwen` concurrently (`ThreadPoolExecutor`).
3. Both the full Markdown (with hyperlink annotations preserved) and the Qwen Vision structured JSON are stored once in `public.resumes` so any new or existing conversation can reuse that `resume_id` without re-running extraction.

---

### Flow 2 — Direct Chat, Turn 1 Auto-Creation, and LangGraph Execution

```mermaid
flowchart TD
    Start["User opens / (Direct ChatWorkspace)"] --> HasRes{"Resume attached?"}
    HasRes -- "No" --> Pick["Upload or select Resume PDF"]
    Pick --> HasRes
    HasRes -- "Yes (0..10 optional jobs)" --> Send["User sends Turn 1 message"]
    Send --> Create["POST /api/v1/conversations (default title 'New Chat')"]
    Create --> Turn["POST /api/v1/conversations/{id}/messages"]
    Turn --> GraphStart["LangGraph START -> route_start"]
    GraphStart -->|"Pre-loaded resume data"| Router["route_intent"]
    Router -->|"No jobs OR analyses exist"| QA["answer_question (OpenAI LLM)"]
    Router -->|"Has jobs AND router sees score/compare intent"| Analyze["analyze_jobs (Structured JobFitAnalysis per JD)"]
    Analyze --> QA
    QA --> AutoTitle{"First message & default title?"}
    AutoTitle -- "Yes" --> TitleLLM["Groq openai/gpt-oss-120b -> 3-5 word title"]
    AutoTitle -- "No" --> Persist["Save user & assistant messages + telemetry"]
    TitleLLM --> Persist
    Persist --> Redirect["Frontend updates URL to /?id={id}"]
```

1. Opening `/` renders `ChatWorkspace` immediately with **no blocking setup form or manual title input**.
2. Sending a message requires a resume (`resume_id`), while **Job Postings are completely optional (`0..10`)**.
3. On Turn 1 from `/`, the frontend calls `POST /api/v1/conversations`, immediately posts the message to `POST /api/v1/conversations/{id}/messages`, and navigates to `/?id={id}`.
4. Inside LangGraph (`build_career_graph`):
   - `route_start` skips extraction nodes because `resume_markdown` and `resume_qwen_json` are already loaded from Supabase.
   - `route_intent` skips the router LLM call when `job_postings` is empty or `job_analyses` already exist; otherwise it asks OpenAI (`RouteDecision`) whether the user explicitly wants fit scoring.
   - If scoring is requested, `analyze_jobs` produces a `JobFitAnalysis` per posting (persisted via `upsert_job_analyses` so future turns reuse cached scores).
   - `answer_question` replies in structured GFM Markdown grounded in the full resume, optional job postings, and any pre-computed analyses.
5. On Turn 1, `ConversationService._generate_title()` calls Groq `openai/gpt-oss-120b` to create a 3–5 word topic title and saves both messages + `usage`/`totals` metadata to `public.messages`.

---

### Flow 3 — Mid-Conversation Updates (Resume Swap, Job Edit, Inline Rename)

| User Action | Endpoint Called | Database Impact |
| :--- | :--- | :--- |
| **Rename chat** (Sidebar Pencil) | `PATCH /api/v1/conversations/{id}` (`title`) | Updates `conversations.title` only. Keeps all messages, jobs, and `job_analyses`. |
| **Swap resume** (Header Resume Pill) | `PATCH /api/v1/conversations/{id}` (`resume_id`) | Updates `conversations.resume_id` and **clears stale `job_analyses`** while preserving chat messages. |
| **Add / Edit / Remove jobs** (Right Panel) | `PUT /api/v1/conversations/{id}/jobs` | Replaces `job_postings` rows for that conversation, **cascading deletion of stale `job_analyses`** while keeping chat messages. |
| **Delete chat** (Sidebar Trash) | `DELETE /api/v1/conversations/{id}` | Deletes conversation and cascades to its `job_postings`, `job_analyses`, and `messages`. Saved `resumes` stay intact. |

---

### Flow 4 — Supabase Entity Relationships

```mermaid
erDiagram
    RESUMES ||--o{ CONVERSATIONS : "referenced by (ON DELETE SET NULL)"
    CONVERSATIONS ||--o{ JOB_POSTINGS : "owns (ON DELETE CASCADE)"
    CONVERSATIONS ||--o{ JOB_ANALYSES : "owns (ON DELETE CASCADE)"
    JOB_POSTINGS ||--o| JOB_ANALYSES : "evaluated by (ON DELETE CASCADE)"
    CONVERSATIONS ||--o{ MESSAGES : "stores history (ON DELETE CASCADE)"

    RESUMES {
        uuid id PK
        text user_id
        text file_name
        text resume_markdown
        jsonb resume_qwen_json
        timestamptz created_at
    }
    CONVERSATIONS {
        uuid id PK
        text user_id
        uuid resume_id FK
        text title
        timestamptz created_at
        timestamptz updated_at
    }
    JOB_POSTINGS {
        uuid id PK
        uuid conversation_id FK
        int job_number
        text job_label
        text raw_text
    }
    JOB_ANALYSES {
        uuid id PK
        uuid conversation_id FK
        uuid job_posting_id FK
        text job_label
        text role_title
        int fit_score
    }
    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        text role
        text content
        jsonb metadata
        timestamptz created_at
    }
```

---

### I. CI/CD & Hosting Configuration (Root)

| File | Use Case |
| :--- | :--- |
| `.github/workflows/ci-cd.yml` | Runs `test-api` (`uv run pytest tests -v`) and `test-web` (`npx tsc --noEmit`) on pushes/PRs to `main`, then on `main` pushes builds & deploys `apps/api` to Cloud Run (`asia-south1`, `--min-instances=0`, `--max-instances=2`, `--memory=512Mi`) and builds `apps/web` with the live Cloud Run URL to deploy `apps/web/out` to Firebase Hosting. |
| `firebase.json` | Configures Firebase Hosting to serve the static export directory `apps/web/out` while ignoring config and `node_modules`. |
| `.firebaserc` | Maps the default Firebase CLI/deploy project alias to `career-intelligence-assistant`. |

---

### Flow 5 — CI/CD & Production Deployment Architecture

```mermaid
flowchart LR
    Push["git push -> main"] --> Tests["test-api (pytest) + test-web (tsc)"]
    Tests -->|"Pass"| BuildAPI["Docker Build & Push -> Artifact Registry (asia-south1)"]
    BuildAPI --> CloudRun["Deploy career-api -> Cloud Run (min=0, max=2)"]
    CloudRun -->|"Injects live API URL"| BuildWeb["Next.js Static Export (apps/web/out)"]
    BuildWeb --> Firebase["Deploy live -> Firebase Hosting (career-intelligence-assistant.web.app)"]
```

1. **Automated Testing:** Every push or pull request to `main` validates backend unit/integration tests and frontend TypeScript compilation.
2. **Backend Deployment (`asia-south1`):** Only pushes (or manual `workflow_dispatch`) to `main` build `apps/api/Dockerfile`, push to Artifact Registry (`career-repo`), and deploy `career-api` with free-tier guardrails (`--min-instances=0`, `--max-instances=2`).
3. **Frontend Deployment:** `deploy-web` injects `deploy-api`'s live Cloud Run URL into `NEXT_PUBLIC_API_URL`, exports static files into `apps/web/out`, and publishes them to `https://career-intelligence-assistant.web.app`.
