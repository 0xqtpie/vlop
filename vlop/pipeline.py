"""Multi-step generation pipelines."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from vlop.generator import Generator
from vlop.types import GenerationRequest, GenerationResult, ModelCapability, Pipeline, PipelineStep


@dataclass
class StepResult:
    """Result from a single pipeline step."""
    step_name: str
    result: GenerationResult | None
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.result is not None and self.error is None


@dataclass
class PipelineResult:
    """Result from running a pipeline."""
    pipeline_name: str
    steps: list[StepResult]
    total_cost: float
    final_output: GenerationResult | None

    @property
    def succeeded(self) -> bool:
        return all(s.succeeded for s in self.steps)

    @property
    def all_outputs(self) -> list[GenerationResult]:
        """Get all successful outputs from the pipeline."""
        return [s.result for s in self.steps if s.result is not None]


class PipelineRunner:
    """Execute multi-step generation pipelines."""

    def __init__(self, generator: Generator | None = None):
        self.generator = generator or Generator()

    async def run(
        self,
        pipeline: Pipeline,
        prompt: str,
        output_dir: Path | None = None,
        on_step_start: Callable[[str], None] | None = None,
        on_step_complete: Callable[[str, StepResult], None] | None = None,
        extra_params: dict[str, Any] | None = None,
    ) -> PipelineResult:
        """
        Run a complete pipeline.

        Args:
            pipeline: Pipeline definition
            prompt: Main prompt (used for all steps unless overridden)
            output_dir: Where to save outputs
            on_step_start: Callback before each step
            on_step_complete: Callback after each step
            extra_params: Additional params passed to all steps
        """
        steps_results: list[StepResult] = []
        total_cost = 0.0

        # Track outputs for chaining between steps
        image_outputs: list[str] = []  # URLs of generated images
        last_video_url: str | None = None

        for step in pipeline.steps:
            if on_step_start:
                on_step_start(step.name)

            step_prompt = step.prompt or prompt

            # Build request based on step type and previous outputs
            request = self._build_step_request(
                step=step,
                prompt=step_prompt,
                image_outputs=image_outputs,
                last_video_url=last_video_url,
                extra_params=extra_params,
            )

            try:
                result = await self.generator.generate(
                    request,
                    output_dir=output_dir,
                )

                step_result = StepResult(step_name=step.name, result=result)
                total_cost += result.cost

                # Update chain state based on output type
                model = self.generator.get_model(step.model)
                if ModelCapability.TEXT_TO_IMAGE in model.capabilities:
                    image_outputs.append(str(result.output_url))
                else:
                    # Video output
                    last_video_url = str(result.output_url)

            except Exception as e:
                step_result = StepResult(
                    step_name=step.name,
                    result=None,
                    error=str(e),
                )

            steps_results.append(step_result)

            if on_step_complete:
                on_step_complete(step.name, step_result)

            # Stop pipeline on failure
            if not step_result.succeeded:
                break

        # Final output is the last successful result
        final_output = None
        for step_result in reversed(steps_results):
            if step_result.result:
                final_output = step_result.result
                break

        return PipelineResult(
            pipeline_name=pipeline.name,
            steps=steps_results,
            total_cost=total_cost,
            final_output=final_output,
        )

    def _build_step_request(
        self,
        step: PipelineStep,
        prompt: str,
        image_outputs: list[str],
        last_video_url: str | None,
        extra_params: dict[str, Any] | None,
    ) -> GenerationRequest:
        """Build generation request for a pipeline step."""
        model = self.generator.get_model(step.model)

        # Merge params: extra_params < step.params
        params = {**(extra_params or {}), **step.params}

        # Determine image inputs based on model capabilities
        image_url = None
        end_image_url = None
        video_url = None

        # For image-to-video, use the most recent image
        if ModelCapability.IMAGE_TO_VIDEO in model.capabilities:
            if image_outputs:
                image_url = image_outputs[-1]

        # For first+last frame, use first and last generated images
        if ModelCapability.FIRST_LAST_FRAME in model.capabilities:
            if len(image_outputs) >= 2:
                image_url = image_outputs[0]
                end_image_url = image_outputs[-1]
            elif len(image_outputs) == 1:
                image_url = image_outputs[0]

        # For video extension, use the last video
        if ModelCapability.VIDEO_EXTEND in model.capabilities:
            video_url = last_video_url

        return GenerationRequest(
            model=step.model,
            prompt=prompt,
            image_url=image_url,
            end_image_url=end_image_url,
            video_url=video_url,
            extra_params=params,
        )


# Pre-built pipeline factories

def text_to_video_pipeline(
    image_model: str = "flux-dev",
    video_model: str = "kling-26-pro",
) -> Pipeline:
    """Create a text -> image -> video pipeline."""
    return Pipeline(
        name="text-to-video",
        description=f"Generate image with {image_model}, then animate with {video_model}",
        steps=[
            PipelineStep(name="generate_image", model=image_model),
            PipelineStep(name="generate_video", model=video_model),
        ],
    )


def keyframe_animation_pipeline(
    image_model: str = "flux-dev",
    video_model: str = "kling-o1",
    first_prompt: str | None = None,
    last_prompt: str | None = None,
) -> Pipeline:
    """
    Create a first+last frame animation pipeline.

    Generates two keyframe images then animates between them.
    """
    return Pipeline(
        name="keyframe-animation",
        description="Generate two keyframes and animate between them",
        steps=[
            PipelineStep(
                name="generate_first_frame",
                model=image_model,
                prompt=first_prompt,
            ),
            PipelineStep(
                name="generate_last_frame",
                model=image_model,
                prompt=last_prompt,
            ),
            PipelineStep(name="animate", model=video_model),
        ],
    )


def text_to_extended_video_pipeline(
    image_model: str = "flux-dev",
    video_model: str = "veo31-i2v",
    extend_model: str = "veo31-extend",
    extensions: int = 1,
) -> Pipeline:
    """
    Create a pipeline that generates video then extends it.

    Args:
        image_model: Model for initial image
        video_model: Model for initial video
        extend_model: Model for video extension
        extensions: Number of times to extend
    """
    steps = [
        PipelineStep(name="generate_image", model=image_model),
        PipelineStep(name="generate_video", model=video_model),
    ]

    for i in range(extensions):
        steps.append(PipelineStep(name=f"extend_{i+1}", model=extend_model))

    return Pipeline(
        name="text-to-extended-video",
        description=f"Generate video and extend {extensions} time(s)",
        steps=steps,
    )


def multi_shot_pipeline(
    prompts: list[str],
    image_model: str = "flux-dev",
    video_model: str = "kling-26-pro",
) -> Pipeline:
    """
    Create a pipeline that generates multiple shots (for later concatenation).

    Each prompt creates one image -> video pair.
    """
    steps = []
    for i, prompt in enumerate(prompts):
        steps.append(PipelineStep(
            name=f"image_{i+1}",
            model=image_model,
            prompt=prompt,
        ))
        steps.append(PipelineStep(
            name=f"video_{i+1}",
            model=video_model,
            prompt=prompt,
        ))

    return Pipeline(
        name="multi-shot",
        description=f"Generate {len(prompts)} shots",
        steps=steps,
    )
