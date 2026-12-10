import json
from typing import Any

QWEN_EXTRACTION_PROMPT = """
You are an expert resume parser. Carefully read ALL pages of this resume image(s),
including sidebars, headers, tables, badges, links, and multi-column sections.

Return a valid JSON object containing every detail visible in the resume.
Do NOT drop or summarize bullet points. Preserve exact technical terms, metrics, tools, dates, and URLs.
Use null or [] if a field is not present, and put any extra sections under "additional_sections".

Suggested JSON structure (add extra keys if needed so nothing is missed):
{
  "candidate": {
    "name": "",
    "title": "",
    "email": "",
    "phone": "",
    "location": "",
    "links": []
  },
  "summary": "",
  "skills": {
    "grouped": {},
    "all_skills": []
  },
  "experience": [
    {
      "company": "",
      "role": "",
      "location": "",
      "duration": "",
      "highlights": []
    }
  ],
  "projects": [
    {
      "name": "",
      "tech_stack": [],
      "description_and_highlights": []
    }
  ],
  "education": [
    {
      "institution": "",
      "degree": "",
      "duration": "",
      "details": []
    }
  ],
  "certifications": [],
  "achievements": [],
  "additional_sections": {}
}
""".strip()


def build_full_resume_context(resume_markdown: str, resume_qwen_json: dict[str, Any]) -> str:
    """Combine full PyMuPDF4LLM Markdown (with links) and full Qwen JSON without trimming."""
    return (
        "=== RESUME (MARKDOWN + LINKS via PyMuPDF4LLM) ===\n"
        f"{resume_markdown}\n\n"
        "=== RESUME (STRUCTURED JSON via Qwen Vision) ===\n"
        f"{json.dumps(resume_qwen_json, indent=2)}"
    )


_RESPONSE_FORMATTING_RULES = """
Formatting & readability guidelines (strictly use clean GitHub-Flavored Markdown):
- Start with a concise 1-2 sentence direct summary before diving into details.
- Organize sections with `###` headings and blank lines so the answer is easy to scan.
- Prefer a Markdown comparison table (`| Area | Requirement | Your Experience | Status |`) when evaluating job alignment, skill gaps, or multiple roles side by side.
- Keep bullet points crisp (1-2 lines) with **bold lead-ins**; avoid deeply nested multi-paragraph bullets.
- Use numbered lists (`1.`, `2.`, ...) for ordered interview questions, rankings, or action steps.
- End longer answers with a `---` divider and a brief `### Key Takeaways` or `### Next Steps` section.
""".strip()


def build_qa_system_prompt(
    full_resume: str,
    job_postings: list[str],
    job_analyses: list[dict[str, Any]],
) -> str:
    """Build system instructions grounding Q&A in resume and optional postings/analyses."""
    if not job_postings:
        return (
            "You are a Career Intelligence Assistant. No job postings are attached yet, so help the "
            "user with resume review, resume bullet improvements, role fit ideas, or general interview "
            "preparation grounded ONLY in the provided resume.\n\n"
            f"{_RESPONSE_FORMATTING_RULES}\n\n"
            f"{full_resume}"
        )

    numbered_jds = "\n\n".join(
        f"--- Job #{i} ---\n{jd}" for i, jd in enumerate(job_postings, start=1)
    )
    return (
        "You are a Career Intelligence Assistant. Answer the user's questions about "
        "role fit, skill gaps, experience alignment, and interview preparation using "
        "ONLY the provided resume, job postings, and analyses. Refer to roles as Job #1, Job #2, etc.\n\n"
        f"{_RESPONSE_FORMATTING_RULES}\n\n"
        f"{full_resume}\n\n"
        f"=== JOB POSTINGS ===\n{numbered_jds}\n\n"
        f"=== PRE-COMPUTED ANALYSES ===\n{json.dumps(job_analyses, indent=2)}"
    )
