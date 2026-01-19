"""Core content generation using fal.ai models."""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import httpx

from vlop.client import FalClient, QueueStatus
from vlop.config import get_settings, load_models_config
from vlop.types import (
    GenerationRequest,
    GenerationResult,
    ModelCapability,
    ModelConfig,
)


class Generator:
    """Unified interface for image and video generation."""

    def __init__(
        self,
        client: FalClient | None = None,
        models: dict[str, ModelConfig] | None = None,
    ):
        """Initialize generator."""
        self.client = client or FalClient()
        self.models = models or load_models_config()
        self.settings = get_settings()

    def get_model(self, name: str) -> ModelConfig:
        """Get model config by name."""
        if name not in self.models:
            raise ValueError(f"Unknown model: {name}. Available: {list(self.models.keys())}")
        return self.models[name]

    def list_models(self, capability: ModelCapability | None = None) -> list[str]:
        """List available models, optionally filtered by capability."""
        if capability is None:
            return list(self.models.keys())
        return [
            name for name, config in self.models.items()
            if capability in config.capabilities
        ]

    async def generate(
        self,
        request: GenerationRequest,
        output_dir: Path | None = None,
        on_status: Callable[[QueueStatus], None] | None = None,
    ) -> GenerationResult:
        """
        Generate content based on request.

        Automatically handles:
        - Image generation (text-to-image)
        - Video generation (image-to-video)
        - First+last frame animation
        - Video extension
        """
        model = self.get_model(request.model)
        output_dir = output_dir or self.settings.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        # Build arguments based on model capabilities
        arguments = self._build_arguments(request, model)

        # Generate
        start_time = datetime.now()
        result = await self.client.generate(
            model.endpoint,
            arguments=arguments,
            on_status=on_status,
        )
        duration = (datetime.now() - start_time).total_seconds()

        # Extract output URL
        output_url = self._extract_output_url(result, model)

        # Calculate cost
        cost = self._calculate_cost(request, model, result)

        # Download to local file
        output_path = await self._download_output(
            output_url,
            output_dir,
            model,
        )

        return GenerationResult(
            request_id=str(uuid.uuid4()),
            model=request.model,
            output_url=output_url,
            output_path=output_path,
            cost=cost,
            duration_seconds=duration,
            metadata={
                "arguments": arguments,
                "raw_result": result,
            },
        )

    def _build_arguments(
        self,
        request: GenerationRequest,
        model: ModelConfig,
    ) -> dict[str, Any]:
        """Build model-specific arguments."""
        args = {**model.default_params, **request.extra_params}

        # Always include prompt if provided
        if request.prompt:
            args["prompt"] = request.prompt

        # Image edit models need image_urls as array (nano-banana-pro/edit)
        if ModelCapability.IMAGE_EDIT in model.capabilities:
            if request.image_url:
                args["image_urls"] = [request.image_url]

        # Image-to-video models need image_url
        if ModelCapability.IMAGE_TO_VIDEO in model.capabilities:
            if request.image_url:
                args["image_url"] = request.image_url

        # First+last frame models (like Kling O1, Veo 3.1 FL)
        if ModelCapability.FIRST_LAST_FRAME in model.capabilities:
            if request.image_url:
                # Different models use different param names
                if "veo" in model.endpoint.lower():
                    args["first_frame_url"] = request.image_url
                else:
                    args["start_image_url"] = request.image_url
            if request.end_image_url:
                if "veo" in model.endpoint.lower():
                    args["last_frame_url"] = request.end_image_url
                else:
                    args["end_image_url"] = request.end_image_url

        # Video extension models
        if ModelCapability.VIDEO_EXTEND in model.capabilities:
            if request.video_url:
                args["video_url"] = request.video_url

        # Duration for video models
        if request.duration and model.max_duration:
            duration_val = min(request.duration, model.max_duration)
            # Handle string vs int duration formats based on model defaults
            default_dur = model.default_params.get("duration")
            if isinstance(default_dur, str):
                if "s" in default_dur:
                    args["duration"] = f"{duration_val}s"
                else:
                    args["duration"] = str(duration_val)
            else:
                args["duration"] = duration_val

        # Reference-to-video models
        if ModelCapability.REFERENCE_TO_VIDEO in model.capabilities:
            if request.reference_images:
                args["image_urls"] = request.reference_images

        # Audio generation for supported models
        # Note: Kling models have audio enabled by default, but it conflicts with end_image_url
        # So we must explicitly disable it when using first+last frame with end_image
        if model.supports_audio:
            if request.generate_audio:
                args["generate_audio"] = True
            elif request.end_image_url and "kling" in model.endpoint.lower():
                # Kling requires audio=False when using end_image_url
                args["generate_audio"] = False

        # Seed for reproducibility
        if request.seed is not None:
            args["seed"] = request.seed

        # Image dimension parameters
        if request.aspect_ratio:
            args["aspect_ratio"] = request.aspect_ratio
        if request.resolution:
            args["resolution"] = request.resolution
        if request.image_size:
            args["image_size"] = request.image_size

        return args

    def _extract_output_url(
        self,
        result: dict[str, Any],
        model: ModelConfig,
    ) -> str:
        """Extract output URL from result based on model type."""
        # Image models typically return images array
        if ModelCapability.TEXT_TO_IMAGE in model.capabilities or ModelCapability.IMAGE_EDIT in model.capabilities:
            if "images" in result and result["images"]:
                img = result["images"][0]
                return img.get("url") or img.get("uri", "")
            # Some models return image directly
            if "image" in result:
                return result["image"].get("url", "")

        # Video models return video object
        if "video" in result:
            return result["video"].get("url", "")

        # Some models return direct URL
        if "url" in result:
            return result["url"]

        # Fallback: try to find any URL in result
        for key in ["output", "result", "data"]:
            if key in result:
                val = result[key]
                if isinstance(val, dict) and "url" in val:
                    return val["url"]
                if isinstance(val, str) and val.startswith("http"):
                    return val

        raise ValueError(f"Could not extract output URL from result: {list(result.keys())}")

    def _calculate_cost(
        self,
        request: GenerationRequest,
        model: ModelConfig,
        result: dict[str, Any],
    ) -> float:
        """Calculate generation cost."""
        if model.cost_unit == "second":
            # Video: cost per second
            duration = request.duration or model.default_params.get("duration", 5)
            if isinstance(duration, str):
                duration = int(duration.replace("s", ""))
            return model.cost_per_unit * duration
        else:
            # Image: cost per megapixel (estimate ~1MP for standard sizes)
            return model.cost_per_unit * 1.0

    async def _download_output(
        self,
        url: str,
        output_dir: Path,
        model: ModelConfig,
    ) -> Path:
        """Download output to local file."""
        # Determine extension based on model type
        if ModelCapability.TEXT_TO_IMAGE in model.capabilities or ModelCapability.IMAGE_EDIT in model.capabilities:
            ext = ".png"
        else:
            ext = ".mp4"

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{model.name}_{timestamp}{ext}"
        output_path = output_dir / filename

        async with httpx.AsyncClient(timeout=120.0) as http:
            response = await http.get(url)
            response.raise_for_status()
            output_path.write_bytes(response.content)

        return output_path


# Convenience functions

async def generate_image(
    prompt: str,
    model: str = "flux-dev",
    output_dir: Path | None = None,
    **kwargs,
) -> GenerationResult:
    """Convenience function for image generation."""
    generator = Generator()
    request = GenerationRequest(
        model=model,
        prompt=prompt,
        extra_params=kwargs,
    )
    return await generator.generate(request, output_dir=output_dir)


async def generate_video(
    prompt: str,
    image_url: str,
    model: str = "kling-26-pro",
    duration: int = 5,
    output_dir: Path | None = None,
    generate_audio: bool = False,
    **kwargs,
) -> GenerationResult:
    """Convenience function for video generation from image."""
    generator = Generator()
    request = GenerationRequest(
        model=model,
        prompt=prompt,
        image_url=image_url,
        duration=duration,
        generate_audio=generate_audio,
        extra_params=kwargs,
    )
    return await generator.generate(request, output_dir=output_dir)


async def generate_keyframe_video(
    prompt: str,
    start_image_url: str,
    end_image_url: str,
    model: str = "kling-26-pro",
    duration: int = 5,
    output_dir: Path | None = None,
    generate_audio: bool = False,
    **kwargs,
) -> GenerationResult:
    """Convenience function for first+last frame video generation."""
    generator = Generator()
    request = GenerationRequest(
        model=model,
        prompt=prompt,
        image_url=start_image_url,
        end_image_url=end_image_url,
        duration=duration,
        generate_audio=generate_audio,
        extra_params=kwargs,
    )
    return await generator.generate(request, output_dir=output_dir)


async def generate_reference_video(
    prompt: str,
    reference_images: list[str],
    model: str = "veo31-ref-to-video",
    duration: int = 8,
    output_dir: Path | None = None,
    generate_audio: bool = False,
    **kwargs,
) -> GenerationResult:
    """Convenience function for reference-to-video generation."""
    generator = Generator()
    request = GenerationRequest(
        model=model,
        prompt=prompt,
        reference_images=reference_images,
        duration=duration,
        generate_audio=generate_audio,
        extra_params=kwargs,
    )
    return await generator.generate(request, output_dir=output_dir)
