"""Tests for generator module."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from vlop.generator import Generator
from vlop.types import GenerationRequest, ModelCapability, ModelConfig


@pytest.fixture
def mock_models():
    return {
        "flux-dev": ModelConfig(
            name="flux-dev",
            endpoint="fal-ai/flux/dev",
            capabilities=[ModelCapability.TEXT_TO_IMAGE],
            cost_per_unit=0.025,
            cost_unit="megapixel",
            default_params={"image_size": "landscape_16_9"},
        ),
        "kling-26-pro": ModelConfig(
            name="kling-26-pro",
            endpoint="fal-ai/kling-video/v2.6/pro/image-to-video",
            capabilities=[ModelCapability.IMAGE_TO_VIDEO],
            cost_per_unit=0.10,
            cost_unit="second",
            max_duration=10,
            default_params={"duration": 5},
        ),
        "kling-o1": ModelConfig(
            name="kling-o1",
            endpoint="fal-ai/kling-video/o1/image-to-video",
            capabilities=[ModelCapability.IMAGE_TO_VIDEO, ModelCapability.FIRST_LAST_FRAME],
            cost_per_unit=0.112,
            cost_unit="second",
            max_duration=10,
            default_params={"duration": "5"},
        ),
    }


class TestGenerator:
    def test_get_model_valid(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = generator.get_model("flux-dev")
        assert model.name == "flux-dev"

    def test_get_model_invalid(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        with pytest.raises(ValueError, match="Unknown model"):
            generator.get_model("nonexistent")

    def test_list_models_all(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        models = generator.list_models()
        assert "flux-dev" in models
        assert "kling-26-pro" in models

    def test_list_models_by_capability(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        image_models = generator.list_models(ModelCapability.TEXT_TO_IMAGE)
        assert "flux-dev" in image_models
        assert "kling-26-pro" not in image_models

    def test_build_arguments_image(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["flux-dev"]
        request = GenerationRequest(model="flux-dev", prompt="a cat")

        args = generator._build_arguments(request, model)

        assert args["prompt"] == "a cat"
        assert args["image_size"] == "landscape_16_9"

    def test_build_arguments_video(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["kling-26-pro"]
        request = GenerationRequest(
            model="kling-26-pro",
            prompt="a cat walking",
            image_url="https://example.com/cat.png",
            duration=5,
        )

        args = generator._build_arguments(request, model)

        assert args["prompt"] == "a cat walking"
        assert args["image_url"] == "https://example.com/cat.png"
        assert args["duration"] == 5

    def test_build_arguments_keyframe(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["kling-o1"]
        request = GenerationRequest(
            model="kling-o1",
            prompt="transform",
            image_url="https://example.com/start.png",
            end_image_url="https://example.com/end.png",
        )

        args = generator._build_arguments(request, model)

        assert args["start_image_url"] == "https://example.com/start.png"
        assert args["end_image_url"] == "https://example.com/end.png"

    def test_build_arguments_with_seed(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["flux-dev"]
        request = GenerationRequest(
            model="flux-dev",
            prompt="a cat",
            seed=12345,
        )

        args = generator._build_arguments(request, model)

        assert args["seed"] == 12345

    def test_calculate_cost_image(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["flux-dev"]
        request = GenerationRequest(model="flux-dev", prompt="test")

        cost = generator._calculate_cost(request, model, {})

        assert cost == 0.025  # cost_per_unit * 1 megapixel

    def test_calculate_cost_video(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["kling-26-pro"]
        request = GenerationRequest(
            model="kling-26-pro",
            prompt="test",
            image_url="https://example.com/img.png",
            duration=5,
        )

        cost = generator._calculate_cost(request, model, {})

        assert cost == 0.50  # 0.10 * 5 seconds

    def test_extract_output_url_image(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["flux-dev"]
        result = {"images": [{"url": "https://example.com/image.png"}]}

        url = generator._extract_output_url(result, model)

        assert url == "https://example.com/image.png"

    def test_extract_output_url_video(self, mock_fal_client, mock_models):
        generator = Generator(client=mock_fal_client, models=mock_models)
        model = mock_models["kling-26-pro"]
        result = {"video": {"url": "https://example.com/video.mp4"}}

        url = generator._extract_output_url(result, model)

        assert url == "https://example.com/video.mp4"
