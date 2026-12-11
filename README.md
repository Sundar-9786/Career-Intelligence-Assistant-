# Career Intelligence Assistant

An AI-powered career intelligence workspace where candidates upload a PDF resume once, chat immediately for resume coaching or interview prep, and optionally attach up to 10 job postings for on-demand structured fit scoring and skill-gap analysis.

Built as a containerized full-stack monorepo with **Next.js 15 (Static Export)**, **FastAPI + LangGraph**, **OpenAI + Groq**, and **Supabase PostgreSQL**, deployed end-to-end with CI/CD on **Firebase Hosting** and **Google Cloud Run**.

---

## Live Links & References

| Resource | URL / Path |
| :--- | :--- |
| **Live Web App (Firebase Hosting)** | https://career-intelligence-assistant.web.app |
| **Live Backend API (Cloud Run, `asia-south1`)** | https://career-api-7ovupm7z4a-el.a.run.app |
| **API Health & Interactive Swagger Docs** | `/api/v1/health` · `/docs` on the Cloud Run URL |
| **Detailed File Inventory & Data Flows** | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) |

---

## 1. Overview

Most resume-review tools either strip formatting with naive text extraction or lock users behind rigid multi-step forms before they can ask a single question. **Career Intelligence Assistant** solves both problems:

- **Dual-Pass Resume Extraction (Parse Once, Reuse Everywhere):** Every uploaded PDF is processed concurrently through `PyMuPDF4LLMLoader` (preserving exact text plus PDF URI hyperlinks) and **Groq `qwen/qwen3.8-27b` Vision** (capturing multi-column layouts, visual hierarchy, badges, and sections as structured JSON). Results are saved in Supabase `public.resumes` so future chats reuse the parsed resume with zero re-extraction cost.
- **Direct Chat Workspace (0-to-10 Optional Jobs):** Users land straight in the chat window—no blocking setup form—and can start asking about resume improvements or interview prep immediately with **0 job postings**, or attach **1–10 job descriptions** anytime in the right panel.
- **On-Demand Structured Fit Scoring:** LangGraph runs structured per-job scoring (`fit_score`, `matching_skills`, `missing_skills`, `experience_alignment`, `interview_focus_areas`) only when the user actually asks to score or compare roles, then caches those scores in PostgreSQL for fast follow-up turns.
- **Persistent Multi-Chat History & Telemetry:** Users can maintain multiple independent conversations, swap resumes or edit job postings mid-chat (with automatic stale-analysis invalidation), rename chats inline, and inspect per-turn LLM call counts and token usage.

---

## 2. Architecture Overview

```mermaid
flowchart TB
    User["User Browser"] --> Web["Next.js 15 Static UI<br/>(Firebase Hosting)"]
    Web -->|"REST + JSON (/api/v1)"| API["FastAPI + LangGraph<br/>(Cloud Run · asia-south1)"]

    subgraph Extraction["Parallel PDF Extraction (On Upload)"]
        API -->|"Thread 1"| PyMuPDF["PyMuPDF4LLM + URI Links<br/>-> Full Markdown"]
        API -->|"Thread 2"| Qwen["Groq qwen/qwen3.8-27b<br/>200 DPI PNGs (<=3 pages) -> JSON"]
    end

    subgraph Orchestration["LangGraph Chat & On-Demand Scoring"]
        API --> Graph["StateGraph Router"]
        Graph -->|"Scoring requested & uncached"| Analyzer["OpenAI gpt-6-luna<br/>Structured JobFitAnalysis"]
        Graph -->|"Grounded Markdown Q&A"| QA["OpenAI gpt-6-luna<br/>Chat Assistant"]
        API -->|"Turn 1 Auto-Title"| TitleLLM["Groq openai/gpt-oss-120b<br/>3-5 Word Topic Title"]
    end

    PyMuPDF --> DB[("Supabase PostgreSQL<br/>(5 Tables + RLS)")]
    Qwen --> DB
    Analyzer --> DB
    QA --> DB
    TitleLLM --> DB
```

### Tech Stack Summary

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Next.js 15 (App Router, `output: "export"`), React, TypeScript, Tailwind CSS v4, TanStack Query, Zod, Recharts, Framer Motion, React Markdown (`remark-gfm`) |
| **Backend** | Python 3.13, FastAPI, LangGraph, LangChain (`langchain-openai`, `langchain-groq`, `langchain-pymupdf4llm`), Pydantic v2, `uv` |
| **Database & Security** | Supabase PostgreSQL (`resumes`, `conversations`, `job_postings`, `job_analyses`, `messages`), Row Level Security (`002_enable_rls.sql`), `sb_secret_` server key |
| **Hosting & CI/CD** | Firebase Hosting (`apps/web/out`), Google Cloud Run (`apps/api/Dockerfile`), Google Artifact Registry (`asia-south1`), GitHub Actions (`.github/workflows/ci-cd.yml`) |

---

## 3. What Would Be Required to Productionize This Solution

The live deployment is built as a clean, observable, end-to-end working system within free-tier constraints. Turning it into a multi-tenant production SaaS would require:

1. **Real Authentication & User-Scoped RLS:** Replace the demo `Active Profile` string (`user_id`) with verified JWT authentication (Supabase Auth or Firebase Auth) validated in FastAPI dependencies, paired with per-user RLS policies (`auth.uid() = user_id`).
2. **Streaming Responses & Async Document Workers:** Add Server-Sent Events (SSE) for token-by-token chat streaming, and move multi-page Vision PDF parsing onto a background queue (e.g., Cloud Tasks or a worker service with status polling) so large resumes never risk HTTP request timeouts.
3. **Edge Rate Limiting, Upload Hardening & Secret Manager:** Enforce per-user rate/token quotas via Redis/Upstash, validate PDF magic bytes and size ceilings strictly at ingestion, and mount provider keys through Google Secret Manager instead of deployment-time env vars.
4. **Automated Eval Suite & Staging Environment:** Add a golden-dataset evaluation pipeline for `JobFitAnalysis` scoring consistency, Playwright E2E smoke tests, and a dedicated staging environment before promoting changes to `main`.

---

## 4. LLM Approach & Decisions

### Orchestration Framework (`LangGraph` vs. Ad-Hoc Chains / Multi-Agent Swarms)
- **Choices considered:** Raw sequential LLM chains, autonomous multi-agent delegation (supervisor + sub-agents), and **LangGraph `StateGraph`**.
- **Final choice:** **LangGraph (`build_career_graph`) with deterministic conditional routing.**
- **Why:** Autonomous agent delegation adds unpredictable latency, extra round-trip tokens, and harder failure modes for a conversational assistant. A single explicit `StateGraph` gives full control over execution paths:
  - `route_start` skips extraction completely when the parsed resume is already loaded from Supabase.
  - `route_intent` skips the routing LLM call whenever `job_postings` is empty (`0`-job mode) or `job_analyses` are already cached.
  - `analyze_jobs` runs **only on demand** when the user explicitly asks to score or compare postings, then persists the structured analyses for subsequent turns.

### Model Choices & Cost / Throughput Trade-Offs
- **Main Reasoning, Routing & Structured Scoring (`gpt-4o-mini` → `gpt-6-luna`):**
  - I initially prototyped with `gpt-4o-mini`, then switched the default model in `apps/api/app/core/config.py` to **`gpt-6-luna`** for a stronger balance of cost efficiency, instruction adherence, and structured analysis quality.
- **Vision Resume Extraction (`qwen/qwen3.8-27b` via Groq):**
  - PDF text extractors alone often scramble multi-column layouts or miss visual badges, while vision-only parsers can drop clickable URLs. Combining `PyMuPDF4LLMLoader` + `pymupdf` link extraction with `qwen/qwen3.8-27b` (`reasoning_effort="none"`, JSON mode, 200 DPI PNGs up to 3 pages) preserves everything without trimming.
  - **Free-tier TPM lesson:** During testing with a 3-page resume, Groq's Free Plan `8K TPM` ceiling triggered `429 Too Many Requests`. Switching to a **Groq Developer key** resolved the token-per-minute bottleneck for multi-page vision payloads.
- **Conversation Auto-Titling (`openai/gpt-oss-120b` via Groq):**
  - Turn 1 generates a clean 3–5 word noun-phrase chat title (`temperature=0.1`, `reasoning_effort="low"`, `reasoning_format="hidden"`), wrapped in explicit `User message: """..."""` delimiters so the titling model never replies conversationally.

### Prompt & Context Management
- **No lossy resume truncation:** `build_full_resume_context()` passes both the complete Markdown (with links) and the full Vision JSON so details never vanish silently.
- **Structured Markdown responses:** `build_qa_system_prompt()` enforces ChatGPT-style GFM output (summary-first answer, `###` sections, comparison tables, key takeaways, and strict grounding so the model never invents resume facts).
- **Cache invalidation on context change:** Swapping the conversation's resume (`PATCH /api/v1/conversations/{id}`) or editing job postings (`PUT /api/v1/conversations/{id}/jobs`) automatically deletes stale `job_analyses` rows while preserving conversation history.

### Guardrails, Quality & Observability
- **Guardrails:** Pydantic structured outputs (`RouteDecision`, `JobFitAnalysis` with `fit_score` bounded `0..100`), Zod validation on frontend inputs (0–10 jobs, min 20 chars per JD), `.pdf` + non-empty byte checks, and `max_vision_pages=3`.
- **Observability:** `apps/api/app/services/observability.py` normalizes token usage (input, output, reasoning, cached tokens) and latency (`openai-processing-ms` header for OpenAI, `total_time` for Groq) across every invocation, surfaces totals directly in the chat footer (`N LLM call(s) · X tokens`), and correlates backend structured JSON logs with `X-Request-ID`.

---

## 5. Key Technical Decisions & Why

### Deployment & CI/CD (`Vercel`, `Railway`, `Cloudflare` vs. `Firebase Hosting + Cloud Run`)
- **What I evaluated:**
  - **Vercel:** Great for Next.js, but bundling a FastAPI + LangGraph + PyMuPDF Python backend inside serverless functions introduces cold/package-size friction.
  - **Railway:** Straightforward container hosting, but limited always-free runway compared to GCP's free monthly quotas.
  - **Cloudflare:** Excellent static CDN, but not ideal for running a stateful/binary-heavy Python PDF + LangGraph container.
- **Final choice (`Firebase Hosting` + `Google Cloud Run` + `Supabase`):**
  - Configured Next.js with `output: "export"` so the entire frontend builds as static assets (`apps/web/out`) served cleanly on **Firebase Hosting** (Spark free tier).
  - Containerized FastAPI (`apps/api/Dockerfile`, `python:3.13-slim` + `uv`) and deployed to **Google Cloud Run** (`asia-south1`) alongside **Supabase PostgreSQL**—keeping frontend and backend deployment inside a single GCP project (`career-intelligence-assistant`) automated via GitHub Actions.

### Cloud Run & Artifact Registry Cost Guardrails
To keep cloud costs predictable and stay inside free-tier limits, `.github/workflows/ci-cd.yml` and GCP Artifact Registry are configured with explicit guardrails:
- **`--min-instances 0`:** Scales Cloud Run down to zero when nobody is using the app, avoiding idle compute charges.
- **`--max-instances 2` (with `--cpu 1 --memory 512Mi --concurrency 20 --timeout 120s`):** Caps horizontal scaling so unexpected traffic or loops cannot trigger runaway billing spikes, while giving each lightweight FastAPI container enough concurrency for up to 20 requests.
- **Artifact Registry Cleanup Policy (`career-repo`):** Keeps only the latest container image (`keepCount: 1`) and automatically deletes older images (`olderThan: 3600s`) so repeated CI/CD builds never accumulate paid Docker storage.
- **Budget Alerts & DB Hardening:** Configured a GCP billing alert, moved Cloud Run to a server-side `sb_secret_` Supabase key, and enabled Row Level Security (`002_enable_rls.sql`) on all 5 tables so public `anon`/`publishable` browser keys cannot query PostgreSQL directly.

---

## 6. Engineering Standards Followed

- **Clean Layered Architecture:** Strict separation across HTTP endpoints (`app/api/v1/endpoints`), business services (`app/services`), database repositories (`app/repositories`), schemas (`app/schemas`), and LangGraph orchestration (`app/agents`), mirrored by feature-sliced frontend folders (`features/chat`, `features/resumes`, `features/analyses`).
- **End-to-End Type & Schema Contracts:** Pydantic v2 validation on the backend paired with TypeScript interfaces, Zod schemas, and TanStack Query cache invalidation on the frontend.
- **Automated Testing & CI Gate:** `12` unit and integration `pytest` cases covering hyperlink extraction, graph routing (0-job mode, cache hit, on-demand scoring), cross-provider telemetry, and full API endpoint flows using in-memory fakes—plus `npx tsc --noEmit` on every push/PR in GitHub Actions (with `paths-ignore: ["**.md"]` so documentation commits don't trigger unnecessary builds).
- **Container & Security Hygiene:** Non-root Docker execution (`appuser`), depth-safe `.env` resolution across local and container paths, structured JSON logging with `X-Request-ID`, RLS enabled across all tables, and `.gitignore` blocking secrets/build artifacts.

---

## 7. How I Used AI Tools in My Development Process

- **MCP Server Integrations:** Connected **Supabase**, **Firebase**, **Google Cloud Run**, and documentation MCP servers directly in my workflow so schema inspection, migrations, security advisor checks, and deployment debugging stayed grounded in live system state.
- **Intentional Context Management:** Maintained [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) as a single architectural source of truth and used structured planning and context compaction across milestones so long multi-day implementation phases stayed accurate.
- **Research, Debugging & Browser-Based Testing:** Used AI assistance for evaluating deployment/LLM trade-offs, scaffolding test cases, and diagnosing real runtime issues (such as the Groq Free Tier 8K TPM `429` error and Cloud Run `config.py` `Path.parents[4]` `IndexError`), followed by live browser-based end-to-end verification across multi-turn chats—while keeping all architectural choices, cost guardrails, and product decisions human-driven.

---

## 8. Personal Reflection & Future Upgrades

Building a reliable AI application takes much more than connecting an LLM endpoint—it requires upfront research, careful planning, unit and integration test cases, observability into token/latency behavior, and real end-to-end deployment verification. Completing the full pipeline from notebook prototyping to a containerized Cloud Run + Firebase + Supabase production deployment gave me practical experience balancing LLM quality, rate limits, security, and cloud cost guardrails.

### Planned Future Upgrades
- **Dedicated Career Copilot Experience:** Evolve the interface further into a specialized, ChatGPT-grade workspace tailored specifically for deep **resume analysis** and **job description analysis**.
- **Relevant Job Discovery:** Add intelligent job matching and search directly inside the assistant based on the candidate's parsed resume skills and career goals.
- **Job Search MCP Tool Integration:** Connect external job-search MCP tools so the LangGraph agent can fetch live, relevant job postings on demand instead of relying solely on manual copy-paste.
- **Automated Job Application Workflows:** Support resume bullet tailoring, fit pre-screening, and streamlined **auto-applying** for verified matching roles.

---

## 9. Local Development Quick Start

### Prerequisites
- Python 3.13+ and [`uv`](https://docs.astral.sh/uv/)
- Node.js 20+ and `npm`
- A Supabase project with [001_initial_schema.sql](supabase/migrations/001_initial_schema.sql) and [002_enable_rls.sql](supabase/migrations/002_enable_rls.sql) applied
- OpenAI API key + Groq API key

### 1. Run the Backend (`apps/api`)
```bash
cd apps/api
cp .env.example .env
# Fill in OPENAI_API_KEY, OPENAI_MODEL (e.g. gpt-6-luna), GROQ_API_KEY, SUPABASE_URL, SUPABASE_KEY (sb_secret_...)
uv sync
uv run uvicorn app.main:app --reload
```
Run backend tests (`12` unit + integration tests):
```bash
uv run pytest tests -v
```

### 2. Run the Frontend (`apps/web`)
```bash
cd apps/web
cp .env.example .env.local
# NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm install
npm run dev
```
Verify TypeScript types:
```bash
npx tsc --noEmit
```
