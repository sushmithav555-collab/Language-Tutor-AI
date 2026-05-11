"""Request and response schemas for the multimodal APIs."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Single chat message used for tutor conversation context."""

    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    """Payload for the AI tutor conversation endpoint."""

    message: str = Field(..., min_length=1, max_length=4000)
    source_language: str = Field(default="English")
    target_language: str = Field(default="Spanish")
    proficiency_level: str = Field(default="Intermediate")
    weak_areas: list[str] = Field(default_factory=list)
    current_topic: str = Field(default="General conversation")
    history: list[ChatMessage] = Field(default_factory=list)


class GrammarIssue(BaseModel):
    """Explainable grammar correction detail."""

    original: str
    corrected: str
    reason: str
    severity: Literal["low", "medium", "high"] = "medium"


class VocabularyTip(BaseModel):
    """Vocabulary guidance returned to the learner."""

    word: str
    meaning: str
    example: str


class ChatResponse(BaseModel):
    """Response shape for tutoring conversations."""

    reply: str
    corrected_text: str
    grammar_issues: list[GrammarIssue]
    vocabulary_tips: list[VocabularyTip]
    confidence_score: float = Field(ge=0.0, le=1.0)
    encouragement: str
    words_learned_delta: int = Field(ge=0)
    difficulty_level: Literal["Easy", "Medium", "Hard"] = "Medium"
    practice_suggestion: str
    next_step: str
    repeated_mistake_focus: list[str] = Field(default_factory=list)
    badge_unlocked: str | None = None


class SpeechResponse(BaseModel):
    """Speech analysis response."""

    transcript: str
    detected_language: str
    pronunciation_score: float = Field(ge=0.0, le=100.0)
    pronunciation_feedback: str
    confidence_score: float = Field(ge=0.0, le=1.0)


class ImageResponse(BaseModel):
    """Image learning response."""

    caption: str
    vocabulary: list[VocabularyTip]
    learning_prompt: str
    confidence_score: float = Field(ge=0.0, le=1.0)


class DailyActivity(BaseModel):
    """Per-day usage snapshot for charts."""

    date: date
    words_learned: int
    accuracy: float
    practice_minutes: int


class ProgressStats(BaseModel):
    """Progress dashboard stats payload."""

    words_learned: int
    accuracy_score: float
    practice_time_minutes: int
    current_streak: int
    badges: list[str]
    daily_activity: list[DailyActivity]
