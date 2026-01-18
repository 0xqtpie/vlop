"""Pytest fixtures for vlop tests."""
import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

# Set a dummy API key for tests
os.environ["FAL_KEY"] = "test-api-key"


@pytest.fixture
def mock_fal_client():
    """Mock fal client for testing without API calls."""
    from vlop.client import FalClient

    client = MagicMock(spec=FalClient)
    client.generate = AsyncMock(return_value={
        "images": [{"url": "https://example.com/image.png"}],
        "video": {"url": "https://example.com/video.mp4"},
    })
    client.upload_file = MagicMock(return_value="https://cdn.fal.ai/uploaded.png")
    client.encode_file = MagicMock(return_value="data:image/png;base64,...")
    return client


@pytest.fixture
def sample_model_config():
    """Sample model configuration."""
    from vlop.types import ModelCapability, ModelConfig

    return ModelConfig(
        name="test-model",
        endpoint="fal-ai/test",
        capabilities=[ModelCapability.TEXT_TO_IMAGE],
        cost_per_unit=0.01,
        cost_unit="megapixel",
        default_params={"size": "1024x1024"},
    )


@pytest.fixture
def sample_video_model_config():
    """Sample video model configuration."""
    from vlop.types import ModelCapability, ModelConfig

    return ModelConfig(
        name="test-video-model",
        endpoint="fal-ai/test-video",
        capabilities=[ModelCapability.IMAGE_TO_VIDEO],
        cost_per_unit=0.10,
        cost_unit="second",
        max_duration=10,
        default_params={"duration": 5},
    )


@pytest.fixture
def temp_output_dir(tmp_path):
    """Temporary output directory."""
    output = tmp_path / "outputs"
    output.mkdir()
    return output


@pytest.fixture
def sample_prompts():
    """Sample prompts for testing."""
    return [
        "A cat playing piano",
        "A dog surfing on waves",
        "A robot painting a landscape",
    ]


@pytest.fixture
def mock_httpx_response():
    """Mock httpx response for download tests."""
    from unittest.mock import MagicMock

    response = MagicMock()
    response.content = b"fake image/video content"
    response.raise_for_status = MagicMock()
    return response
