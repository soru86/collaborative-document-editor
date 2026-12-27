"""Process liveness. Compose waits on this before starting the web container."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    """Return ok when the process can run a query."""

    db.execute(text("SELECT 1"))
    return HealthResponse(status="ok")
