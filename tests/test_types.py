"""Tests for type definitions."""
import pytest
from datetime import datetime

from vlop.types import (
    ModelCapability,
    ModelConfig,
    GenerationRequest,
    GenerationResult,
    Pipeline,
    PipelineStep,
    CostSummary,
)


class TestModelCapability:
    def test_enum_values(self):
        assert ModelCapability.TEXT_TO_IMAGE.value == "text_to_image"
        assert ModelCapability.IMAGE_TO_VIDEO.value == "image_to_video"
        assert ModelCapability.FIRST_LAST_FRAME.value == "first_last_frame"
        assert ModelCapability.VIDEO_EXTEND.value == "video_extend"


class TestModelConfig:
    def test_basic_creation(self):
        config = ModelConfig(
            name="test",
            endpoint="fal-ai/test",
            capabilities=[ModelCapability.TEXT_TO_IMAGE],
            cost_per_unit=0.01,
            cost_unit="megapixel",
        )
        assert config.name == "test"
        assert config.endpoint == "fal-ai/test"
        assert ModelCapability.TEXT_TO_IMAGE in config.capabilities

    def test_default_params(self):
        config = ModelConfig(
            name="test",
            endpoint="fal-ai/test",
            capabilities=[],
            cost_per_unit=0.01,
            cost_unit="second",
            default_params={"duration": 5},
        )
        assert config.default_params["duration"] == 5

    def test_video_model_config(self):
        config = ModelConfig(
            name="video-test",
            endpoint="fal-ai/video",
            capabilities=[ModelCapability.IMAGE_TO_VIDEO],
            cost_per_unit=0.10,
            cost_unit="second",
            max_duration=10,
            supports_audio=True,
        )
        assert config.max_duration == 10
        assert config.supports_audio is True


class TestGenerationRequest:
    def test_basic_request(self):
        request = GenerationRequest(
            model="flux-dev",
            prompt="A cat",
        )
        assert request.model == "flux-dev"
        assert request.prompt == "A cat"
        assert request.image_url is None

    def test_video_request(self):
        request = GenerationRequest(
            model="kling-26-pro",
            prompt="A cat walking",
            image_url="https://example.com/cat.png",
            duration=5,
        )
        assert request.image_url == "https://example.com/cat.png"
        assert request.duration == 5

    def test_keyframe_request(self):
        request = GenerationRequest(
            model="kling-o1",
            prompt="Transform",
            image_url="https://example.com/start.png",
            end_image_url="https://example.com/end.png",
        )
        assert request.image_url is not None
        assert request.end_image_url is not None


class TestGenerationResult:
    def test_basic_result(self):
        result = GenerationResult(
            request_id="test-123",
            model="flux-dev",
            output_url="https://example.com/output.png",
            cost=0.025,
            duration_seconds=5.5,
        )
        assert result.request_id == "test-123"
        assert result.cost == 0.025


class TestPipeline:
    def test_pipeline_creation(self):
        pipeline = Pipeline(
            name="test-pipeline",
            description="Test",
            steps=[
                PipelineStep(name="step1", model="flux-dev"),
                PipelineStep(name="step2", model="kling-26-pro"),
            ],
        )
        assert len(pipeline.steps) == 2
        assert pipeline.steps[0].name == "step1"

    def test_step_with_custom_prompt(self):
        step = PipelineStep(
            name="custom",
            model="flux-dev",
            prompt="Custom prompt",
        )
        assert step.prompt == "Custom prompt"


class TestCostSummary:
    def test_default_values(self):
        summary = CostSummary()
        assert summary.total_cost == 0.0
        assert summary.generation_count == 0
        assert summary.by_model == {}
        assert summary.by_date == {}

    def test_with_data(self):
        summary = CostSummary(
            total_cost=1.50,
            generation_count=5,
            by_model={"flux-dev": 0.50, "kling-26-pro": 1.00},
            by_date={"2026-01-18": 1.50},
        )
        assert summary.total_cost == 1.50
        assert summary.by_model["flux-dev"] == 0.50
