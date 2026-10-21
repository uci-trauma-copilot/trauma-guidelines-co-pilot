"""Backend health endpoint."""

from fastapi import APIRouter


router = APIRouter(tags=["health"])


@router.get("/api/health")
def health() -> dict[str, str]:
    """Report that the backend is running."""
    return {"status": "ok", "service": "backend"}
