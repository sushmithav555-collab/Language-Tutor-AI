"""Speech-to-text and pronunciation feedback service."""

from __future__ import annotations

import logging
import os
from difflib import SequenceMatcher

from openai import OpenAI

from backend.core.config import settings
from backend.models.schemas import SpeechResponse

logger = logging.getLogger(__name__)


class SpeechService:
    """Handles audio transcription and simple pronunciation scoring."""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def process_audio(self, temp_path: str, target_phrase: str) -> SpeechResponse:
        """Transcribe an audio clip and produce learner-friendly feedback."""
        try:
            transcript = self._transcribe_audio(temp_path)
            cleaned_target = target_phrase.strip()
            ratio = SequenceMatcher(None, transcript.lower(), cleaned_target.lower()).ratio() if cleaned_target else 0.82
            score = round((ratio if cleaned_target else 0.82) * 100, 1)

            if cleaned_target:
                feedback = (
                    "Your pronunciation is close. Focus on rhythm and word endings."
                    if score >= 75
                    else "Try slowing down and stressing each syllable more clearly."
                )
            else:
                feedback = "Clear speech detected. Add a target phrase in the UI for more precise pronunciation coaching."

            return SpeechResponse(
                transcript=transcript,
                detected_language="auto",
                pronunciation_score=score,
                pronunciation_feedback=feedback,
                confidence_score=round(min(0.98, max(0.6, score / 100)), 2),
            )
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def _transcribe_audio(self, temp_path: str) -> str:
        """Use Whisper via OpenAI when available, otherwise return a demo fallback."""
        if self.client is None:
            logger.info("OPENAI_API_KEY not configured. Using fallback speech transcript.")
            return "Hello, I am practicing my pronunciation with LingoGuide AI."

        with open(temp_path, "rb") as audio_file:
            transcription = self.client.audio.transcriptions.create(
                model=settings.openai_whisper_model,
                file=audio_file,
            )
        return transcription.text
