"""Cost tracking and alerts."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Callable

from vlop.types import CostSummary, GenerationResult


class CostTracker:
    """Track generation costs with persistence."""

    def __init__(
        self,
        storage_path: Path | None = None,
        alert_threshold: float = 10.0,
        on_alert: Callable[[float, float], None] | None = None,
    ):
        """
        Initialize cost tracker.

        Args:
            storage_path: Path to store cost history (JSON)
            alert_threshold: Alert when total exceeds this (USD)
            on_alert: Callback when threshold exceeded (current, threshold)
        """
        self.storage_path = storage_path or Path("outputs/.cost_history.json")
        self.alert_threshold = alert_threshold
        self.on_alert = on_alert
        self._summary = self._load()

    def _load(self) -> CostSummary:
        """Load cost history from storage."""
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text())
                return CostSummary(**data)
            except Exception:
                pass
        return CostSummary()

    def _save(self):
        """Save cost history to storage."""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.storage_path.write_text(
            self._summary.model_dump_json(indent=2)
        )

    def record(self, result: GenerationResult):
        """Record a generation result's cost."""
        self._summary.total_cost += result.cost
        self._summary.generation_count += 1

        # Track by model
        if result.model not in self._summary.by_model:
            self._summary.by_model[result.model] = 0.0
        self._summary.by_model[result.model] += result.cost

        # Track by date
        today = date.today().isoformat()
        if today not in self._summary.by_date:
            self._summary.by_date[today] = 0.0
        self._summary.by_date[today] += result.cost

        self._save()

        # Check alert threshold
        if self._summary.total_cost >= self.alert_threshold:
            if self.on_alert:
                self.on_alert(self._summary.total_cost, self.alert_threshold)

    def record_cost(self, model: str, cost: float):
        """Record a cost directly (without a full result)."""
        self._summary.total_cost += cost
        self._summary.generation_count += 1

        if model not in self._summary.by_model:
            self._summary.by_model[model] = 0.0
        self._summary.by_model[model] += cost

        today = date.today().isoformat()
        if today not in self._summary.by_date:
            self._summary.by_date[today] = 0.0
        self._summary.by_date[today] += cost

        self._save()

        # Check alert threshold
        if self._summary.total_cost >= self.alert_threshold:
            if self.on_alert:
                self.on_alert(self._summary.total_cost, self.alert_threshold)

    def get_summary(self) -> CostSummary:
        """Get current cost summary."""
        return self._summary

    def get_today_cost(self) -> float:
        """Get today's spending."""
        today = date.today().isoformat()
        return self._summary.by_date.get(today, 0.0)

    def reset(self):
        """Reset all cost tracking."""
        self._summary = CostSummary()
        self._save()

    def report(self) -> str:
        """Generate a human-readable cost report."""
        lines = [
            "=== vlop Cost Report ===",
            f"Total: ${self._summary.total_cost:.2f}",
            f"Generations: {self._summary.generation_count}",
            "",
            "By Model:",
        ]

        if self._summary.by_model:
            for model, cost in sorted(
                self._summary.by_model.items(),
                key=lambda x: x[1],
                reverse=True,
            ):
                lines.append(f"  {model}: ${cost:.2f}")
        else:
            lines.append("  (no data)")

        lines.append("")
        lines.append("Recent Days:")

        if self._summary.by_date:
            for day, cost in sorted(
                self._summary.by_date.items(),
                reverse=True,
            )[:7]:
                lines.append(f"  {day}: ${cost:.2f}")
        else:
            lines.append("  (no data)")

        return "\n".join(lines)


# Global tracker instance
_tracker: CostTracker | None = None


def get_tracker(
    storage_path: Path | None = None,
    alert_threshold: float = 10.0,
) -> CostTracker:
    """Get or create global cost tracker."""
    global _tracker
    if _tracker is None:
        _tracker = CostTracker(
            storage_path=storage_path,
            alert_threshold=alert_threshold,
        )
    return _tracker


def reset_tracker():
    """Reset the global tracker."""
    global _tracker
    _tracker = None
