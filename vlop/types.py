"""Core type definitions for vlop."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


class ModelCapability(str, Enum):
    """What a model can do."""
    TEXT_TO_IMAGE = "text_to_image"
    IMAGE_EDIT = "image_edit"
    IMAGE_TO_VIDEO = "image_to_video"
    FIRST_LAST_FRAME = "first_last_frame"
    VIDEO_EXTEND = "video_extend"
    TEXT_TO_VIDEO = "text_to_video"
    REFERENCE_TO_VIDEO = "reference_to_video"


class ModelConfig(BaseModel):
    """Configuration for a single model."""
    name: str
    endpoint: str
    capabilities: list[ModelCapability]
    cost_per_unit: float  # Per second for video, per megapixel for image
    cost_unit: Literal["second", "megapixel"]
    default_params: dict[str, Any] = Field(default_factory=dict)
    max_duration: int | None = None  # Seconds, for video models
    supported_resolutions: list[str] = Field(default_factory=list)
    supports_audio: bool = False


class GenerationRequest(BaseModel):
    """Request to generate content."""
    model: str
    prompt: str
    image_url: str | None = None
    end_image_url: str | None = None  # For first+last frame models
    video_url: str | None = None  # For video extend models
    reference_images: list[str] = Field(default_factory=list)  # For reference-to-video
    duration: int | None = None
    seed: int | None = None
    generate_audio: bool = False  # For models with audio support
    aspect_ratio: str | None = None  # For image models (e.g., "16:9", "1:1")
    resolution: str | None = None  # For nano-banana models ("1K", "2K", "4K")
    image_size: str | None = None  # For flux models (e.g., "landscape_16_9")
    extra_params: dict[str, Any] = Field(default_factory=dict)


class GenerationResult(BaseModel):
    """Result from a generation."""
    request_id: str
    model: str
    output_url: str
    output_path: Path | None = None
    cost: float
    duration_seconds: float
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)


class PipelineStep(BaseModel):
    """A step in a pipeline."""
    name: str
    model: str
    prompt: str | None = None  # Can inherit from pipeline
    params: dict[str, Any] = Field(default_factory=dict)


class Pipeline(BaseModel):
    """Multi-step generation pipeline."""
    name: str
    description: str = ""
    steps: list[PipelineStep]
    default_prompt: str | None = None


class BatchJob(BaseModel):
    """A batch processing job."""
    id: str
    requests: list[GenerationRequest]
    concurrency: int = 3
    priority: int = 0
    created_at: datetime = Field(default_factory=datetime.now)


class JobStatus(str, Enum):
    """Status of a batch job."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class CostSummary(BaseModel):
    """Cost tracking summary."""
    total_cost: float = 0.0
    by_model: dict[str, float] = Field(default_factory=dict)
    by_date: dict[str, float] = Field(default_factory=dict)
    generation_count: int = 0
