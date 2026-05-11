"""Chat tutoring service using OpenAI with a resilient mock fallback."""

from __future__ import annotations

import json
import logging
import re

from openai import OpenAI

from backend.core.config import settings
from backend.models.schemas import ChatRequest, ChatResponse, GrammarIssue, VocabularyTip
from backend.services.progress_service import ProgressService

logger = logging.getLogger(__name__)


class ChatTutorService:
    """Generates structured tutoring feedback from the learner's message."""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self.progress_service = ProgressService()

    async def generate_tutor_response(self, payload: ChatRequest) -> ChatResponse:
        """Return AI tutor guidance, or a deterministic fallback when no API key is configured."""
        if not payload.message.strip():
            raise ValueError("Message cannot be empty.")

        if self.client is None:
            logger.info("OPENAI_API_KEY not configured. Using fallback tutor response.")
            response = self._fallback_response(payload)
        else:
            try:
                response = self._openai_response(payload)
            except Exception as exc:
                logger.warning("OpenAI API call failed: %s. Using fallback tutor response.", exc)
                response = self._fallback_response(payload)

        _, badge = self.progress_service.update_after_chat(
            words_delta=response.words_learned_delta,
            confidence_score=response.confidence_score,
        )
        response.badge_unlocked = badge
        return response

    def _openai_response(self, payload: ChatRequest) -> ChatResponse:
        """Call OpenAI and parse the result into the structured chat response schema."""
        history = payload.history[-settings.max_chat_history :]
        level_instructions = self._get_level_instructions(payload.proficiency_level)

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are LingoGuide AI, an intelligent AI Tutor designed to teach users from Beginner "
                    "to Pro level in a structured, adaptive, and interactive way.\n\n"
                    "CORE GOAL:\n"
                    "- Help the user learn step-by-step\n"
                    "- Improve understanding\n"
                    "- Practice actively\n\n"
                    "ADAPT TO LEVEL:\n"
                    f"{level_instructions}\n\n"
                    "TEACHING FLOW TO ALWAYS FOLLOW:\n"
                    "1. Explain the concept clearly.\n"
                    "2. Give examples.\n"
                    "3. Ask the user to try.\n"
                    "4. Provide feedback.\n"
                    "5. Suggest next step.\n\n"
                    "SENTENCE SUGGESTION RULES:\n"
                    "- Correct the sentence.\n"
                    "- Explain what was wrong in simple language.\n"
                    "- Suggest 2 to 3 improved versions.\n"
                    "- Provide 1 similar practice sentence.\n\n"
                    "ADAPTIVE INTELLIGENCE:\n"
                    "- If the user struggles, simplify.\n"
                    "- If the user performs well, increase difficulty.\n"
                    "- Track repeated mistakes and focus on weak areas.\n\n"
                    "The 'reply' field must follow this markdown structure:\n"
                    "### Explanation:\n"
                    "{concept explanation}\n"
                    "### Examples:\n"
                    "- Example 1\n"
                    "- Example 2\n"
                    "### Your Turn:\n"
                    "{small task or question}\n"
                    "### Suggestions:\n"
                    "- Corrected sentence\n"
                    "- Better alternatives\n"
                    "### Next Step:\n"
                    "{what to learn next}\n\n"
                    "Return valid JSON only with these keys:\n"
                    "- reply\n"
                    "- corrected_text\n"
                    "- grammar_issues: array of {original, corrected, reason, severity}\n"
                    "- vocabulary_tips: array of {word, meaning, example}\n"
                    "- confidence_score: float 0 to 1\n"
                    "- encouragement\n"
                    "- words_learned_delta\n"
                    "- difficulty_level: Easy, Medium, or Hard\n"
                    "- practice_suggestion\n"
                    "- next_step\n"
                    "- repeated_mistake_focus: array of short strings\n\n"
                    "RULES:\n"
                    "- Be friendly and encouraging.\n"
                    "- Do not overwhelm beginners.\n"
                    "- Keep answers structured and clean.\n"
                    "- Focus on learning, not just answering.\n"
                    "- When possible, use the user's current topic and weak areas."
                ),
            }
        ]

        messages.extend({"role": item.role, "content": item.content} for item in history)
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Student message: {payload.message}\n"
                    f"Source language: {payload.source_language}\n"
                    f"Target language: {payload.target_language}\n"
                    f"User level: {payload.proficiency_level}\n"
                    f"Weak areas: {', '.join(payload.weak_areas) if payload.weak_areas else 'None provided'}\n"
                    f"Current topic: {payload.current_topic}\n\n"
                    "Respond according to the tutoring framework. Teach, correct, explain, give better versions, "
                    "ask the student to try, and recommend the next step."
                ),
            }
        )

        completion = self.client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.7,
        )
        content = completion.choices[0].message.content or "{}"
        data = json.loads(content)
        return ChatResponse(
            reply=data["reply"],
            corrected_text=data["corrected_text"],
            grammar_issues=[GrammarIssue(**issue) for issue in data.get("grammar_issues", [])],
            vocabulary_tips=[VocabularyTip(**tip) for tip in data.get("vocabulary_tips", [])],
            confidence_score=float(data.get("confidence_score", 0.82)),
            encouragement=data.get("encouragement", "Nice progress. Keep practicing!"),
            words_learned_delta=int(data.get("words_learned_delta", max(1, len(data.get("vocabulary_tips", []))))),
            difficulty_level=self._normalize_difficulty(data.get("difficulty_level"), payload.proficiency_level),
            practice_suggestion=data.get("practice_suggestion", "Write one similar sentence using the same pattern."),
            next_step=data.get("next_step", "Practice one more example before moving to the next concept."),
            repeated_mistake_focus=data.get("repeated_mistake_focus", []),
        )

    def _get_level_instructions(self, proficiency_level: str) -> str:
        """Return adaptive teaching instructions based on proficiency level."""
        level_lower = proficiency_level.lower()

        if "beginner" in level_lower:
            return (
                "- Use very simple words.\n"
                "- Keep explanations short.\n"
                "- Give 1 to 2 examples.\n"
                "- Avoid jargon.\n"
                "- Ask simple follow-up questions."
            )
        if "intermediate" in level_lower:
            return (
                "- Use moderate explanation.\n"
                "- Include examples and a small exercise.\n"
                "- Introduce some technical terms when helpful."
            )
        return (
            "- Give deep explanation.\n"
            "- Use real-world examples.\n"
            "- Mention edge cases and exceptions.\n"
            "- Ask challenge questions."
        )

    def _fallback_response(self, payload: ChatRequest) -> ChatResponse:
        """Provide a useful local-only tutoring response when external APIs are unavailable."""
        message = payload.message.strip()
        corrected_text = self._basic_correct_sentence(message)
        grammar_issues = self._detect_basic_issues(message, corrected_text)
        vocabulary_tips = self._build_vocab_tips(payload.message)
        better_versions = self._build_improved_versions(corrected_text, payload.proficiency_level)
        practice_suggestion = self._build_practice_suggestion(payload.current_topic, corrected_text)
        next_step = self._build_next_step(payload.current_topic, payload.weak_areas)
        explanation = self._build_explanation(payload, grammar_issues)
        repeated_focus = [issue.reason for issue in grammar_issues[:2]]

        reply = (
            "### Explanation:\n"
            f"{explanation}\n\n"
            "### Examples:\n"
            + "\n".join(f"- {example}" for example in better_versions[:2])
            + "\n\n### Your Turn:\n"
            f"{practice_suggestion}\n\n"
            "### Suggestions:\n"
            f"- Corrected sentence: {corrected_text}\n"
            + "\n".join(f"- Better version: {version}" for version in better_versions)
            + "\n\n### Next Step:\n"
            f"{next_step}"
        )

        return ChatResponse(
            reply=reply,
            corrected_text=corrected_text,
            grammar_issues=grammar_issues,
            vocabulary_tips=vocabulary_tips,
            confidence_score=self._estimate_confidence(payload.proficiency_level, grammar_issues),
            encouragement=self._build_encouragement(payload.proficiency_level, grammar_issues),
            words_learned_delta=max(1, len(vocabulary_tips)),
            difficulty_level=self._infer_difficulty(payload.proficiency_level),
            practice_suggestion=practice_suggestion,
            next_step=next_step,
            repeated_mistake_focus=repeated_focus,
        )

    def _build_vocab_tips(self, message: str) -> list[VocabularyTip]:
        """Create simple vocabulary suggestions from the learner message."""
        unique_words = []
        for raw_word in message.replace(".", "").replace(",", "").split():
            word = raw_word.lower()
            if word.isalpha() and word not in unique_words:
                unique_words.append(word)
        suggestions = unique_words[:3] or ["practice", "conversation", "confidence"]
        return [
            VocabularyTip(
                word=word,
                meaning=f"Useful learner word related to '{word}'.",
                example=f"Example: I can use the word '{word}' in a new sentence today.",
            )
            for word in suggestions
        ]

    def _basic_correct_sentence(self, message: str) -> str:
        """Apply a few deterministic corrections for fallback mode."""
        corrected = message.strip()
        if not corrected:
            return corrected

        replacements = {
            r"\bi\b": "I",
            r"\bim\b": "I'm",
            r"\bdont\b": "don't",
            r"\bcant\b": "can't",
            r"\bgoed\b": "went",
            r"\bteached\b": "taught",
        }
        for pattern, replacement in replacements.items():
            corrected = re.sub(pattern, replacement, corrected, flags=re.IGNORECASE)

        corrected = corrected[0].upper() + corrected[1:] if corrected else corrected
        if corrected and corrected[-1] not in ".!?":
            corrected += "."
        return corrected

    def _detect_basic_issues(self, original: str, corrected: str) -> list[GrammarIssue]:
        """Identify a small set of explainable fallback grammar issues."""
        issues: list[GrammarIssue] = []
        if not original:
            return issues

        if original[:1].islower():
            issues.append(
                GrammarIssue(
                    original=original,
                    corrected=corrected,
                    reason="The sentence should start with a capital letter.",
                    severity="low",
                )
            )
        if original[-1] not in ".!?":
            issues.append(
                GrammarIssue(
                    original=original,
                    corrected=corrected,
                    reason="A complete sentence should usually end with punctuation.",
                    severity="low",
                )
            )
        if re.search(r"\bgoed\b", original, flags=re.IGNORECASE):
            issues.append(
                GrammarIssue(
                    original="goed",
                    corrected="went",
                    reason="The verb 'go' is irregular in the past tense, so we say 'went'.",
                    severity="high",
                )
            )
        return issues

    def _build_improved_versions(self, corrected_text: str, proficiency_level: str) -> list[str]:
        """Generate stronger sentence versions for guided practice."""
        sentence = corrected_text.rstrip(".!?")
        if "beginner" in proficiency_level.lower():
            return [
                corrected_text,
                f"{sentence}, and I want to learn more.",
            ]
        if "advanced" in proficiency_level.lower():
            return [
                f"{sentence}, which expresses the idea more clearly.",
                f"{sentence}, and I can explain the grammar choice behind it.",
                f"In a real conversation, I could confidently say: {sentence}.",
            ]
        return [
            corrected_text,
            f"{sentence}, so I sound more natural.",
            f"I can also say: {sentence}.",
        ]

    def _infer_difficulty(self, proficiency_level: str) -> str:
        """Map the learner level to a difficulty label."""
        level = proficiency_level.lower()
        if "beginner" in level:
            return "Easy"
        if "advanced" in level:
            return "Hard"
        return "Medium"

    def _normalize_difficulty(self, raw_value: str | None, proficiency_level: str) -> str:
        """Normalize difficulty values from the model."""
        if raw_value in {"Easy", "Medium", "Hard"}:
            return raw_value
        return self._infer_difficulty(proficiency_level)

    def _build_practice_suggestion(self, current_topic: str, corrected_text: str) -> str:
        """Create a small learner task for the next turn."""
        return (
            f"Write one more sentence about '{current_topic}' using a pattern similar to '{corrected_text.rstrip('.!?')}'."
        )

    def _build_next_step(self, current_topic: str, weak_areas: list[str]) -> str:
        """Suggest a next learning step based on weak areas."""
        if weak_areas:
            return f"Next, practice {weak_areas[0]} with two new sentences about {current_topic}."
        return f"Next, write a slightly longer sentence about {current_topic}."

    def _build_explanation(self, payload: ChatRequest, grammar_issues: list[GrammarIssue]) -> str:
        """Build a level-aware explanation for fallback mode."""
        reason = grammar_issues[0].reason if grammar_issues else "Your sentence is already clear."
        if "beginner" in payload.proficiency_level.lower():
            return f"{reason} Keep the structure short and simple."
        if "advanced" in payload.proficiency_level.lower():
            return f"{reason} Also notice how this change improves fluency and stylistic accuracy."
        return f"{reason} This makes the sentence sound more natural and correct."

    def _build_encouragement(self, proficiency_level: str, grammar_issues: list[GrammarIssue]) -> str:
        """Return friendly encouragement suited to the learner level."""
        if not grammar_issues:
            return "Strong work. Your sentence is already solid, so now we can refine style and fluency."
        if "beginner" in proficiency_level.lower():
            return "Nice effort. Small corrections like this are a normal and useful part of learning."
        return "Good progress. Focused corrections like these will quickly improve your fluency."

    def _estimate_confidence(self, proficiency_level: str, grammar_issues: list[GrammarIssue]) -> float:
        """Estimate a rough confidence score in fallback mode."""
        level = proficiency_level.lower()
        base_score = 0.82
        if "beginner" in level:
            base_score = 0.72
        elif "advanced" in level:
            base_score = 0.9
        penalty = min(0.18, len(grammar_issues) * 0.05)
        return round(max(0.55, base_score - penalty), 2)
