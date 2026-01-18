"""Tests for cost tracking module."""
import pytest
from datetime import date
from pathlib import Path

from vlop.cost import CostTracker, get_tracker, reset_tracker
from vlop.types import GenerationResult


@pytest.fixture
def temp_cost_file(tmp_path):
    """Temporary cost storage file."""
    return tmp_path / ".cost_history.json"


@pytest.fixture
def sample_result():
    """Sample generation result for testing."""
    return GenerationResult(
        request_id="test-123",
        model="flux-dev",
        output_url="https://example.com/output.png",
        cost=0.025,
        duration_seconds=5.0,
    )


class TestCostTracker:
    def test_initial_state(self, temp_cost_file):
        tracker = CostTracker(storage_path=temp_cost_file)
        summary = tracker.get_summary()

        assert summary.total_cost == 0.0
        assert summary.generation_count == 0

    def test_record_cost(self, temp_cost_file, sample_result):
        tracker = CostTracker(storage_path=temp_cost_file)
        tracker.record(sample_result)

        summary = tracker.get_summary()
        assert summary.total_cost == 0.025
        assert summary.generation_count == 1
        assert "flux-dev" in summary.by_model
        assert date.today().isoformat() in summary.by_date

    def test_record_multiple_costs(self, temp_cost_file):
        tracker = CostTracker(storage_path=temp_cost_file)

        result1 = GenerationResult(
            request_id="1",
            model="flux-dev",
            output_url="https://example.com/1.png",
            cost=0.025,
            duration_seconds=5.0,
        )
        result2 = GenerationResult(
            request_id="2",
            model="kling-26-pro",
            output_url="https://example.com/2.mp4",
            cost=0.50,
            duration_seconds=10.0,
        )

        tracker.record(result1)
        tracker.record(result2)

        summary = tracker.get_summary()
        assert summary.total_cost == 0.525
        assert summary.generation_count == 2
        assert summary.by_model["flux-dev"] == 0.025
        assert summary.by_model["kling-26-pro"] == 0.50

    def test_record_cost_direct(self, temp_cost_file):
        tracker = CostTracker(storage_path=temp_cost_file)
        tracker.record_cost("custom-model", 1.00)

        summary = tracker.get_summary()
        assert summary.total_cost == 1.00
        assert summary.by_model["custom-model"] == 1.00

    def test_persistence(self, temp_cost_file, sample_result):
        # Record with first tracker
        tracker1 = CostTracker(storage_path=temp_cost_file)
        tracker1.record(sample_result)

        # Create new tracker, should load persisted data
        tracker2 = CostTracker(storage_path=temp_cost_file)
        summary = tracker2.get_summary()

        assert summary.total_cost == 0.025
        assert summary.generation_count == 1

    def test_reset(self, temp_cost_file, sample_result):
        tracker = CostTracker(storage_path=temp_cost_file)
        tracker.record(sample_result)
        tracker.reset()

        summary = tracker.get_summary()
        assert summary.total_cost == 0.0
        assert summary.generation_count == 0

    def test_today_cost(self, temp_cost_file, sample_result):
        tracker = CostTracker(storage_path=temp_cost_file)
        tracker.record(sample_result)

        today_cost = tracker.get_today_cost()
        assert today_cost == 0.025

    def test_alert_callback(self, temp_cost_file):
        alert_calls = []

        def on_alert(current, threshold):
            alert_calls.append((current, threshold))

        tracker = CostTracker(
            storage_path=temp_cost_file,
            alert_threshold=0.05,
            on_alert=on_alert,
        )

        # First record - under threshold
        tracker.record_cost("test", 0.02)
        assert len(alert_calls) == 0

        # Second record - exceeds threshold
        tracker.record_cost("test", 0.04)
        assert len(alert_calls) == 1
        assert alert_calls[0][0] == 0.06  # total cost
        assert alert_calls[0][1] == 0.05  # threshold

    def test_report_format(self, temp_cost_file, sample_result):
        tracker = CostTracker(storage_path=temp_cost_file)
        tracker.record(sample_result)

        report = tracker.report()

        assert "vlop Cost Report" in report
        assert "Total: $0.03" in report or "Total: $0.02" in report
        assert "flux-dev" in report


class TestGlobalTracker:
    def test_get_tracker_singleton(self):
        reset_tracker()
        tracker1 = get_tracker()
        tracker2 = get_tracker()
        assert tracker1 is tracker2

    def test_reset_tracker(self):
        reset_tracker()
        tracker1 = get_tracker()
        reset_tracker()
        tracker2 = get_tracker()
        assert tracker1 is not tracker2
