from pydantic import BaseModel, Field


class JobFitAnalysis(BaseModel):
    """Structured fit evaluation for a single job posting."""

    job_label: str = Field(description="Label such as 'Job #1', 'Job #2'")
    role_title: str = Field(description="Inferred job title from the posting")
    fit_score: int = Field(ge=0, le=100, description="Overall fit score from 0 to 100")
    matching_skills: list[str] = Field(
        description="Candidate skills and experience matching the role"
    )
    missing_skills: list[str] = Field(
        description="Required or preferred skills missing from the resume"
    )
    experience_alignment: str = Field(
        description="Summary of how the candidate's experience aligns"
    )
    interview_focus_areas: list[str] = Field(
        description="Key topics or questions to prepare for"
    )


class RouteDecision(BaseModel):
    """Intent decision determining whether on-demand job scoring should run."""

    run_job_analysis: bool = Field(
        description=(
            "True ONLY if the user asks to score, rank, or run a structured fit comparison "
            "across the job postings (e.g., 'score all jobs', 'compare my fit across all roles'). "
            "False for normal Q&A about skills, gaps, experience alignment, or interview prep."
        )
    )
