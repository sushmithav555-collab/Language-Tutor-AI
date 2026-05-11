"""Progress storage and gamification helpers."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from backend.core.config import settings
from backend.models.schemas import DailyActivity, ProgressStats


class ProgressService:
    """Simple JSON-backed progress store for local demos and MVPs."""

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = store_path or settings.progress_store_path
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_store()

    def _ensure_store(self) -> None:
        if self.store_path.exists():
            return

        today = date.today()
        seed = {
            "words_learned": 48,
            "accuracy_score": 87.0,
            "practice_time_minutes": 125,
            "current_streak": 6,
            "badges": ["First Conversation", "3-Day Streak", "Vocabulary Builder"],
            "daily_activity": [
                {
                    "date": (today - timedelta(days=offset)).isoformat(),
                    "words_learned": max(2, 10 - offset),
                    "accuracy": round(72 + (offset * 2.7), 1),
                    "practice_minutes": 12 + offset * 3,
                }
                for offset in range(6, -1, -1)
            ],
        }
        self.store_path.write_text(json.dumps(seed, indent=2), encoding="utf-8")

    def _read_store(self) -> dict:
        return json.loads(self.store_path.read_text(encoding="utf-8"))

    def _write_store(self, data: dict) -> None:
        self.store_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def get_progress(self) -> ProgressStats:
        """Load current progress data into the API schema."""
        data = self._read_store()
        data["daily_activity"] = [DailyActivity(**row) for row in data["daily_activity"]]
        return ProgressStats(**data)

    def update_after_chat(self, words_delta: int, confidence_score: float) -> tuple[ProgressStats, str | None]:
        """Update stats after a tutor interaction and optionally unlock a badge."""
        data = self._read_store()
        data["words_learned"] += max(words_delta, 0)
        data["practice_time_minutes"] += 5

        current_accuracy = data["accuracy_score"]
        blended_accuracy = ((current_accuracy * 0.85) + (confidence_score * 100 * 0.15))
        data["accuracy_score"] = round(min(100.0, max(0.0, blended_accuracy)), 1)

        today_str = date.today().isoformat()
        daily_activity = data["daily_activity"]
        if daily_activity and daily_activity[-1]["date"] == today_str:
            daily_activity[-1]["words_learned"] += max(words_delta, 0)
            daily_activity[-1]["accuracy"] = data["accuracy_score"]
            daily_activity[-1]["practice_minutes"] += 5
        else:
            daily_activity.append(
                {
                    "date": today_str,
                    "words_learned": max(words_delta, 0),
                    "accuracy": data["accuracy_score"],
                    "practice_minutes": 5,
                }
            )
            data["daily_activity"] = daily_activity[-7:]

        badge = None
        if data["words_learned"] >= 75 and "Word Explorer" not in data["badges"]:
            data["badges"].append("Word Explorer")
            badge = "Word Explorer"

        data["current_streak"] = self._estimate_streak(data["daily_activity"])
        self._write_store(data)
        return self.get_progress(), badge

    def _estimate_streak(self, activity: list[dict]) -> int:
        """Approximate streak from the most recent daily activity entries."""
        streak = 0
        expected = date.today()
        for entry in reversed(activity):
            entry_date = datetime.fromisoformat(entry["date"]).date()
            if entry_date == expected and entry["practice_minutes"] > 0:
                streak += 1
                expected -= timedelta(days=1)
            else:
                break
        return streak
