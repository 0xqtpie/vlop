"""Batch processing with concurrency control."""
from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from vlop.generator import Generator
from vlop.pipeline import PipelineResult, PipelineRunner
from vlop.types import GenerationRequest, GenerationResult, Pipeline


@dataclass
class BatchProgress:
    """Progress update for batch processing."""
    completed: int
    total: int
    current_item: str
    failed: int = 0
    estimated_remaining: float | None = None


@dataclass
class BatchResult:
    """Result from batch processing."""
    job_id: str
    total_requests: int
    completed: int
    failed: int
    results: list[GenerationResult | None]
    errors: list[str | None]
    total_cost: float
    duration_seconds: float

    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.completed / self.total_requests

    @property
    def successful_results(self) -> list[GenerationResult]:
        """Get only successful results."""
        return [r for r in self.results if r is not None]


class BatchProcessor:
    """Process multiple generation requests with concurrency control."""

    def __init__(
        self,
        generator: Generator | None = None,
        max_concurrency: int = 3,
    ):
        self.generator = generator or Generator()
        self.max_concurrency = max_concurrency

    async def process(
        self,
        requests: list[GenerationRequest],
        output_dir: Path | None = None,
        on_progress: Callable[[BatchProgress], None] | None = None,
        concurrency: int | None = None,
    ) -> BatchResult:
        """
        Process multiple requests with controlled concurrency.

        Args:
            requests: List of generation requests
            output_dir: Output directory for all generations
            on_progress: Progress callback
            concurrency: Override default concurrency
        """
        job_id = str(uuid.uuid4())[:8]
        start_time = datetime.now()

        concurrency = concurrency or self.max_concurrency
        semaphore = asyncio.Semaphore(concurrency)

        # Track progress
        completed = 0
        failed = 0
        total = len(requests)
        results: list[GenerationResult | None] = [None] * total
        errors: list[str | None] = [None] * total

        async def process_one(idx: int, request: GenerationRequest):
            nonlocal completed, failed

            async with semaphore:
                try:
                    result = await self.generator.generate(
                        request,
                        output_dir=output_dir,
                    )
                    results[idx] = result
                    completed += 1
                except Exception as e:
                    errors[idx] = str(e)
                    failed += 1

                if on_progress:
                    on_progress(BatchProgress(
                        completed=completed + failed,
                        total=total,
                        current_item=request.model,
                        failed=failed,
                    ))

        # Process all requests
        tasks = [
            process_one(i, req)
            for i, req in enumerate(requests)
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

        duration = (datetime.now() - start_time).total_seconds()
        total_cost = sum(r.cost for r in results if r)

        return BatchResult(
            job_id=job_id,
            total_requests=total,
            completed=completed,
            failed=failed,
            results=results,
            errors=errors,
            total_cost=total_cost,
            duration_seconds=duration,
        )

    async def process_pipelines(
        self,
        pipelines: list[tuple[Pipeline, str]],  # (pipeline, prompt) pairs
        output_dir: Path | None = None,
        on_progress: Callable[[BatchProgress], None] | None = None,
        concurrency: int | None = None,
    ) -> list[PipelineResult]:
        """
        Process multiple pipelines with controlled concurrency.

        Args:
            pipelines: List of (pipeline, prompt) tuples
            output_dir: Output directory for all generations
            on_progress: Progress callback
            concurrency: Override default concurrency
        """
        concurrency = concurrency or self.max_concurrency
        semaphore = asyncio.Semaphore(concurrency)

        runner = PipelineRunner(self.generator)
        results: list[PipelineResult | None] = [None] * len(pipelines)
        completed = 0
        failed = 0

        async def run_one(idx: int, pipeline: Pipeline, prompt: str):
            nonlocal completed, failed

            async with semaphore:
                try:
                    result = await runner.run(
                        pipeline,
                        prompt,
                        output_dir=output_dir,
                    )
                    results[idx] = result
                    if result.succeeded:
                        completed += 1
                    else:
                        failed += 1
                except Exception as e:
                    from vlop.pipeline import StepResult
                    results[idx] = PipelineResult(
                        pipeline_name=pipeline.name,
                        steps=[StepResult(step_name="error", result=None, error=str(e))],
                        total_cost=0,
                        final_output=None,
                    )
                    failed += 1

                if on_progress:
                    on_progress(BatchProgress(
                        completed=completed + failed,
                        total=len(pipelines),
                        current_item=pipeline.name,
                        failed=failed,
                    ))

        tasks = [
            run_one(i, pipeline, prompt)
            for i, (pipeline, prompt) in enumerate(pipelines)
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

        return [r for r in results if r is not None]


# Convenience functions

async def batch_generate(
    prompts: list[str],
    model: str = "flux-dev",
    concurrency: int = 3,
    output_dir: Path | None = None,
    on_progress: Callable[[BatchProgress], None] | None = None,
    **kwargs,
) -> BatchResult:
    """Convenience function for batch image generation."""
    requests = [
        GenerationRequest(model=model, prompt=p, extra_params=kwargs)
        for p in prompts
    ]
    processor = BatchProcessor(max_concurrency=concurrency)
    return await processor.process(
        requests,
        output_dir=output_dir,
        on_progress=on_progress,
    )


async def batch_video_generate(
    items: list[tuple[str, str]],  # (prompt, image_url) pairs
    model: str = "kling-26-pro",
    duration: int = 5,
    concurrency: int = 3,
    output_dir: Path | None = None,
    on_progress: Callable[[BatchProgress], None] | None = None,
    **kwargs,
) -> BatchResult:
    """Convenience function for batch video generation from images."""
    requests = [
        GenerationRequest(
            model=model,
            prompt=prompt,
            image_url=image_url,
            duration=duration,
            extra_params=kwargs,
        )
        for prompt, image_url in items
    ]
    processor = BatchProcessor(max_concurrency=concurrency)
    return await processor.process(
        requests,
        output_dir=output_dir,
        on_progress=on_progress,
    )


async def batch_pipeline_generate(
    prompts: list[str],
    image_model: str = "flux-dev",
    video_model: str = "kling-26-pro",
    concurrency: int = 2,
    output_dir: Path | None = None,
    on_progress: Callable[[BatchProgress], None] | None = None,
) -> list[PipelineResult]:
    """Convenience function for batch text->image->video pipeline."""
    from vlop.pipeline import text_to_video_pipeline

    pipeline = text_to_video_pipeline(image_model, video_model)
    pipelines = [(pipeline, prompt) for prompt in prompts]

    processor = BatchProcessor(max_concurrency=concurrency)
    return await processor.process_pipelines(
        pipelines,
        output_dir=output_dir,
        on_progress=on_progress,
    )
