from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Liveness/readiness probe for Cloud Run."""
    return {"status": "ok"}
