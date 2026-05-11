"""Chat tutor endpoint."""

import logging

from fastapi import APIRouter, HTTPException

from backend.models.schemas import ChatRequest, ChatResponse
from backend.services.chat_service import ChatTutorService

router = APIRouter()
logger = logging.getLogger(__name__)
chat_service = ChatTutorService()


@router.post("", response_model=ChatResponse)
async def chat_with_tutor(payload: ChatRequest) -> ChatResponse:
    """Process a tutoring conversation and return structured feedback."""
    try:
        return await chat_service.generate_tutor_response(payload)
    except ValueError as exc:
        logger.warning("Validation error in chat route: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Unexpected chat processing failure")
        raise HTTPException(status_code=500, detail="Unable to process chat request right now.") from exc
