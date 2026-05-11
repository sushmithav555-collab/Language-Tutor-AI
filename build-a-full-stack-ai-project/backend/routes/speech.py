"""Speech practice endpoint."""

import logging
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.models.schemas import SpeechResponse
from backend.services.speech_service import SpeechService

router = APIRouter()
logger = logging.getLogger(__name__)
speech_service = SpeechService()


@router.post("", response_model=SpeechResponse)
async def analyze_speech(
    audio: UploadFile = File(...),
    target_phrase: str = Form(default=""),
) -> SpeechResponse:
    """Transcribe audio and generate pronunciation feedback."""
    try:
        suffix = f"_{audio.filename}" if audio.filename else ".wav"
        with NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await audio.read())
            temp_path = temp_file.name
        return await speech_service.process_audio(temp_path=temp_path, target_phrase=target_phrase)
    except ValueError as exc:
        logger.warning("Validation error in speech route: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Unexpected speech processing failure")
        raise HTTPException(status_code=500, detail="Unable to analyze the audio right now.") from exc
