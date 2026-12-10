from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.dependencies.services import get_resume_service
from app.schemas.resume import ResumeResponse, ResumeSummary
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    user_id: str = Form(..., min_length=1, max_length=128),
    file: UploadFile = File(...),
    service: ResumeService = Depends(get_resume_service),
) -> dict:
    """Upload a PDF resume, parse via PyMuPDF4LLM + Qwen, and store in Supabase."""
    pdf_bytes = await file.read()
    return service.upload_and_parse(
        user_id=user_id,
        file_name=file.filename or "resume.pdf",
        pdf_bytes=pdf_bytes,
    )


@router.get("", response_model=list[ResumeSummary])
def list_resumes(
    user_id: str = Query(..., min_length=1, max_length=128),
    service: ResumeService = Depends(get_resume_service),
) -> list[dict]:
    """List saved resumes for a user."""
    return service.list_by_user(user_id)


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: str,
    service: ResumeService = Depends(get_resume_service),
) -> dict:
    """Fetch a single parsed resume by ID."""
    return service.get_by_id(resume_id)
