"""Progress dashboard endpoint."""

import logging

from fastapi import APIRouter, HTTPException

from backend.models.schemas import ProgressStats
from backend.services.progress_service import ProgressService

router = APIRouter()
logger = logging.getLogger(__name__)
progress_service = ProgressService()


@router.get("", response_model=ProgressStats)
def get_progress() -> ProgressStats:
    """Return current user progress for dashboard visualizations."""
    try:
        return progress_service.get_progress()
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Unexpected progress retrieval failure")
        raise HTTPException(status_code=500, detail="Unable to load progress stats.") from exc
