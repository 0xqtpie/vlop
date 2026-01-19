"""Command-line interface for vlop."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

app = typer.Typer(
    name="vlop",
    help="Video automation toolkit using fal.ai",
    no_args_is_help=True,
)
console = Console()


@app.command()
def image(
    prompt: str = typer.Argument(..., help="Text prompt for image generation"),
    model: str = typer.Option("flux-dev", "--model", "-m", help="Image model to use"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    seed: Optional[int] = typer.Option(None, "--seed", "-s", help="Random seed"),
    enhance: bool = typer.Option(False, "--enhance", "-e", help="Enhance prompt with LLM"),
    aspect_ratio: Optional[str] = typer.Option(None, "--aspect-ratio", "-ar", help="Aspect ratio (e.g., 16:9, 1:1) - for nano-banana"),
    resolution: Optional[str] = typer.Option(None, "--resolution", "-r", help="Resolution (1K, 2K, 4K) - for nano-banana"),
    image_size: Optional[str] = typer.Option(None, "--image-size", "-is", help="Image size (landscape_16_9, square_hd, etc.) - for flux"),
):
    """Generate an image from text."""
    from vlop.generator import generate_image
    from vlop.cost import get_tracker
    from vlop.types import ModelCapability

    async def run():
        actual_prompt = prompt
        if enhance:
            from vlop.enhance import enhance_prompt
            console.print("[dim]Enhancing prompt...[/dim]")
            actual_prompt = await enhance_prompt(prompt, model, ModelCapability.TEXT_TO_IMAGE)
            console.print(f"[dim]Enhanced: {actual_prompt[:100]}...[/dim]")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(f"Generating image with {model}...", total=None)

            extra = {}
            if seed is not None:
                extra["seed"] = seed
            if aspect_ratio is not None:
                extra["aspect_ratio"] = aspect_ratio
            if resolution is not None:
                extra["resolution"] = resolution
            if image_size is not None:
                extra["image_size"] = image_size

            result = await generate_image(
                prompt=actual_prompt,
                model=model,
                output_dir=output,
                **extra,
            )

        console.print(f"[green]Done![/green] Output: {result.output_path}")
        console.print(f"Cost: ${result.cost:.3f}")

        tracker = get_tracker()
        tracker.record(result)

    asyncio.run(run())


@app.command("edit-image")
def edit_image(
    prompt: str = typer.Argument(..., help="Edit instructions"),
    image_path: Path = typer.Argument(..., help="Input image to edit"),
    model: str = typer.Option("nano-banana-pro-edit", "--model", "-m", help="Image edit model"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    seed: Optional[int] = typer.Option(None, "--seed", "-s", help="Random seed"),
    enhance: bool = typer.Option(False, "--enhance", "-e", help="Enhance prompt with LLM"),
    aspect_ratio: Optional[str] = typer.Option(None, "--aspect-ratio", "-ar", help="Aspect ratio (e.g., 16:9, 1:1, auto)"),
    resolution: Optional[str] = typer.Option(None, "--resolution", "-r", help="Resolution (1K, 2K, 4K)"),
):
    """Edit an existing image with a text prompt."""
    from vlop.client import FalClient
    from vlop.generator import Generator
    from vlop.cost import get_tracker
    from vlop.types import GenerationRequest, ModelCapability

    async def run():
        actual_prompt = prompt
        if enhance:
            from vlop.enhance import enhance_prompt
            console.print("[dim]Enhancing prompt...[/dim]")
            actual_prompt = await enhance_prompt(prompt, model, ModelCapability.IMAGE_EDIT)
            console.print(f"[dim]Enhanced: {actual_prompt[:100]}...[/dim]")

        # Handle local file vs URL
        image_url = str(image_path)
        if image_path.exists():
            console.print(f"Uploading {image_path}...")
            client = FalClient()
            image_url = client.upload_file(image_path)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(f"Editing image with {model}...", total=None)

            generator = Generator()
            request = GenerationRequest(
                model=model,
                prompt=actual_prompt,
                image_url=image_url,
                seed=seed,
                aspect_ratio=aspect_ratio,
                resolution=resolution,
            )
            result = await generator.generate(request, output_dir=output)

        console.print(f"[green]Done![/green] Output: {result.output_path}")
        console.print(f"Cost: ${result.cost:.3f}")

        tracker = get_tracker()
        tracker.record(result)

    asyncio.run(run())


@app.command()
def video(
    prompt: str = typer.Argument(..., help="Text prompt for video"),
    image_path: Path = typer.Argument(..., help="Input image path or URL"),
    model: str = typer.Option("kling-26-pro", "--model", "-m", help="Video model to use"),
    duration: int = typer.Option(5, "--duration", "-d", help="Video duration in seconds"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    enhance: bool = typer.Option(False, "--enhance", "-e", help="Enhance prompt with LLM"),
    audio: bool = typer.Option(False, "--audio", "-a", help="Generate native audio"),
):
    """Generate a video from an image."""
    from vlop.client import FalClient
    from vlop.generator import generate_video
    from vlop.cost import get_tracker
    from vlop.types import ModelCapability

    async def run():
        actual_prompt = prompt
        if enhance:
            from vlop.enhance import enhance_prompt
            console.print("[dim]Enhancing prompt...[/dim]")
            actual_prompt = await enhance_prompt(prompt, model, ModelCapability.IMAGE_TO_VIDEO)
            console.print(f"[dim]Enhanced: {actual_prompt[:100]}...[/dim]")

        # Handle local file vs URL
        image_url = str(image_path)
        if image_path.exists():
            console.print(f"Uploading {image_path}...")
            client = FalClient()
            image_url = client.upload_file(image_path)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(f"Generating video with {model}...", total=None)

            result = await generate_video(
                prompt=actual_prompt,
                image_url=image_url,
                model=model,
                duration=duration,
                output_dir=output,
                generate_audio=audio,
            )

        console.print(f"[green]Done![/green] Output: {result.output_path}")
        console.print(f"Cost: ${result.cost:.3f}")

        tracker = get_tracker()
        tracker.record(result)

    asyncio.run(run())


@app.command("ref-video")
def ref_video(
    prompt: str = typer.Argument(..., help="Text prompt for video"),
    references: list[Path] = typer.Argument(..., help="Reference images (up to 3)"),
    model: str = typer.Option("veo31-ref-to-video", "--model", "-m", help="Video model to use"),
    duration: int = typer.Option(8, "--duration", "-d", help="Video duration in seconds"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    enhance: bool = typer.Option(False, "--enhance", "-e", help="Enhance prompt with LLM"),
    audio: bool = typer.Option(False, "--audio", "-a", help="Generate native audio"),
):
    """Generate a video from reference images (up to 3)."""
    from vlop.client import FalClient
    from vlop.generator import generate_reference_video
    from vlop.cost import get_tracker
    from vlop.types import ModelCapability

    async def run():
        actual_prompt = prompt
        if enhance:
            from vlop.enhance import enhance_prompt
            console.print("[dim]Enhancing prompt...[/dim]")
            actual_prompt = await enhance_prompt(prompt, model, ModelCapability.REFERENCE_TO_VIDEO)
            console.print(f"[dim]Enhanced: {actual_prompt[:100]}...[/dim]")

        # Upload reference images
        client = FalClient()
        reference_urls = []
        for ref_path in references[:3]:  # Max 3 references
            if ref_path.exists():
                console.print(f"Uploading {ref_path}...")
                reference_urls.append(client.upload_file(ref_path))
            else:
                reference_urls.append(str(ref_path))  # Assume URL

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(f"Generating video with {model}...", total=None)

            result = await generate_reference_video(
                prompt=actual_prompt,
                reference_images=reference_urls,
                model=model,
                duration=duration,
                output_dir=output,
                generate_audio=audio,
            )

        console.print(f"[green]Done![/green] Output: {result.output_path}")
        console.print(f"Cost: ${result.cost:.3f}")

        tracker = get_tracker()
        tracker.record(result)

    asyncio.run(run())


@app.command()
def animate(
    first_image: Path = typer.Argument(..., help="First frame image"),
    last_image: Path = typer.Argument(..., help="Last frame image"),
    prompt: str = typer.Argument(..., help="Motion/transition prompt"),
    model: str = typer.Option("kling-26-pro", "--model", "-m", help="Video model with first+last frame support"),
    duration: int = typer.Option(5, "--duration", "-d", help="Video duration in seconds"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
    enhance: bool = typer.Option(False, "--enhance", "-e", help="Enhance prompt with LLM"),
    audio: bool = typer.Option(False, "--audio", "-a", help="Generate native audio"),
):
    """Animate between two existing images (first+last frame)."""
    from vlop.client import FalClient
    from vlop.generator import generate_keyframe_video
    from vlop.cost import get_tracker
    from vlop.types import ModelCapability

    async def run():
        actual_prompt = prompt
        if enhance:
            from vlop.enhance import enhance_prompt
            console.print("[dim]Enhancing prompt...[/dim]")
            actual_prompt = await enhance_prompt(prompt, model, ModelCapability.FIRST_LAST_FRAME)
            console.print(f"[dim]Enhanced: {actual_prompt[:100]}...[/dim]")

        # Upload images
        client = FalClient()
        console.print(f"Uploading {first_image.name}...")
        first_url = client.upload_file(first_image) if first_image.exists() else str(first_image)
        console.print(f"Uploading {last_image.name}...")
        last_url = client.upload_file(last_image) if last_image.exists() else str(last_image)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task(f"Animating with {model}...", total=None)

            result = await generate_keyframe_video(
                prompt=actual_prompt,
                start_image_url=first_url,
                end_image_url=last_url,
                model=model,
                duration=duration,
                output_dir=output,
                generate_audio=audio,
            )

        console.print(f"[green]Done![/green] Output: {result.output_path}")
        console.print(f"Cost: ${result.cost:.3f}")

        tracker = get_tracker()
        tracker.record(result)

    asyncio.run(run())


@app.command()
def pipeline(
    prompt: str = typer.Argument(..., help="Text prompt"),
    image_model: str = typer.Option("flux-dev", "--image-model", "-i", help="Model for image generation"),
    video_model: str = typer.Option("kling-26-pro", "--video-model", "-v", help="Model for video generation"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
):
    """Run text -> image -> video pipeline."""
    from vlop.pipeline import PipelineRunner, text_to_video_pipeline
    from vlop.cost import get_tracker

    async def run():
        pipe = text_to_video_pipeline(
            image_model=image_model,
            video_model=video_model,
        )

        runner = PipelineRunner()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Running pipeline...", total=len(pipe.steps))

            def on_step_start(name: str):
                progress.update(task, description=f"Running: {name}")

            def on_step_complete(name: str, result):
                progress.update(task, advance=1, description=f"Completed: {name}")

            result = await runner.run(
                pipe,
                prompt,
                output_dir=output,
                on_step_start=on_step_start,
                on_step_complete=on_step_complete,
            )

        if result.succeeded:
            console.print(f"[green]Pipeline complete![/green]")
            if result.final_output:
                console.print(f"Final output: {result.final_output.output_path}")
        else:
            console.print(f"[red]Pipeline failed![/red]")
            for step in result.steps:
                if step.error:
                    console.print(f"  {step.step_name}: {step.error}")

        console.print(f"Total cost: ${result.total_cost:.3f}")

        # Track costs
        tracker = get_tracker()
        for step in result.steps:
            if step.result:
                tracker.record(step.result)

    asyncio.run(run())


@app.command()
def keyframe(
    first_prompt: str = typer.Argument(..., help="Prompt for first frame"),
    last_prompt: str = typer.Argument(..., help="Prompt for last frame"),
    animation_prompt: str = typer.Option("", "--animate", "-a", help="Prompt for animation (default: use first prompt)"),
    image_model: str = typer.Option("flux-dev", "--image-model", "-i", help="Model for image generation"),
    video_model: str = typer.Option("kling-o1", "--video-model", "-v", help="Model for first+last frame video"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
):
    """Generate video from first and last frame prompts (keyframe animation)."""
    from vlop.pipeline import PipelineRunner, keyframe_animation_pipeline
    from vlop.cost import get_tracker

    async def run():
        pipe = keyframe_animation_pipeline(
            image_model=image_model,
            video_model=video_model,
            first_prompt=first_prompt,
            last_prompt=last_prompt,
        )

        runner = PipelineRunner()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Running keyframe pipeline...", total=len(pipe.steps))

            def on_step_complete(name: str, result):
                progress.update(task, advance=1, description=f"Completed: {name}")

            anim_prompt = animation_prompt or first_prompt
            result = await runner.run(
                pipe,
                anim_prompt,
                output_dir=output,
                on_step_complete=on_step_complete,
            )

        if result.succeeded:
            console.print(f"[green]Keyframe animation complete![/green]")
            if result.final_output:
                console.print(f"Output: {result.final_output.output_path}")
        else:
            console.print(f"[red]Pipeline failed![/red]")

        console.print(f"Total cost: ${result.total_cost:.3f}")

        tracker = get_tracker()
        for step in result.steps:
            if step.result:
                tracker.record(step.result)

    asyncio.run(run())


@app.command()
def models(
    capability: Optional[str] = typer.Option(None, "--capability", "-c", help="Filter by capability"),
):
    """List available models."""
    from vlop.config import load_models_config
    from vlop.types import ModelCapability

    models_config = load_models_config()

    table = Table(title="Available Models")
    table.add_column("Name", style="cyan")
    table.add_column("Capabilities", style="green")
    table.add_column("Cost", style="yellow")
    table.add_column("Max Duration", style="magenta")
    table.add_column("Audio", style="blue")

    filter_cap = None
    if capability:
        try:
            filter_cap = ModelCapability(capability)
        except ValueError:
            console.print(f"[yellow]Unknown capability: {capability}[/yellow]")
            console.print(f"Available: {[c.value for c in ModelCapability]}")
            return

    for name, config in sorted(models_config.items()):
        if filter_cap and filter_cap not in config.capabilities:
            continue

        caps = ", ".join(c.value for c in config.capabilities)
        cost = f"${config.cost_per_unit:.3f}/{config.cost_unit}"
        duration = f"{config.max_duration}s" if config.max_duration else "-"
        audio = "✓" if config.supports_audio else "-"
        table.add_row(name, caps, cost, duration, audio)

    console.print(table)


@app.command()
def cost():
    """Show cost report."""
    from vlop.cost import get_tracker

    tracker = get_tracker()
    console.print(tracker.report())


@app.command()
def concat(
    videos: list[Path] = typer.Argument(..., help="Video files to concatenate"),
    output: Path = typer.Option(..., "--output", "-o", help="Output file"),
    method: str = typer.Option("demuxer", "--method", help="Concat method: demuxer (fast) or filter (flexible)"),
):
    """Concatenate multiple videos."""
    from vlop.ffmpeg import FFmpeg

    async def run():
        ffmpeg = FFmpeg()

        # Verify all files exist
        for v in videos:
            if not v.exists():
                console.print(f"[red]File not found: {v}[/red]")
                raise typer.Exit(1)

        console.print(f"Concatenating {len(videos)} videos...")
        result = await ffmpeg.concatenate(videos, output, method=method)

        info = await ffmpeg.probe(result)
        console.print(f"[green]Done![/green] Output: {result}")
        console.print(f"Duration: {info.duration:.1f}s, Resolution: {info.width}x{info.height}")

    asyncio.run(run())


@app.command()
def trim(
    video: Path = typer.Argument(..., help="Input video file"),
    output: Path = typer.Option(..., "--output", "-o", help="Output file"),
    start: Optional[float] = typer.Option(None, "--start", "-s", help="Start time in seconds"),
    end: Optional[float] = typer.Option(None, "--end", "-e", help="End time in seconds"),
    duration: Optional[float] = typer.Option(None, "--duration", "-d", help="Duration in seconds"),
):
    """Trim a video."""
    from vlop.ffmpeg import FFmpeg

    async def run():
        ffmpeg = FFmpeg()

        if not video.exists():
            console.print(f"[red]File not found: {video}[/red]")
            raise typer.Exit(1)

        console.print(f"Trimming {video}...")
        result = await ffmpeg.trim(video, output, start=start, end=end, duration=duration)

        info = await ffmpeg.probe(result)
        console.print(f"[green]Done![/green] Output: {result}")
        console.print(f"Duration: {info.duration:.1f}s")

    asyncio.run(run())


@app.command()
def info(
    video: Path = typer.Argument(..., help="Video file to inspect"),
):
    """Show video file information."""
    from vlop.ffmpeg import FFmpeg

    async def run():
        ffmpeg = FFmpeg()

        if not video.exists():
            console.print(f"[red]File not found: {video}[/red]")
            raise typer.Exit(1)

        info = await ffmpeg.probe(video)

        table = Table(title=f"Video Info: {video.name}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Duration", f"{info.duration:.2f}s")
        table.add_row("Resolution", f"{info.width}x{info.height}")
        table.add_row("FPS", f"{info.fps:.2f}")
        table.add_row("Codec", info.codec)
        table.add_row("Has Audio", "Yes" if info.has_audio else "No")
        table.add_row("File Size", f"{info.file_size / 1024 / 1024:.2f} MB")

        console.print(table)

    asyncio.run(run())


@app.command()
def batch(
    prompts_file: Path = typer.Argument(..., help="File with prompts (one per line)"),
    model: str = typer.Option("flux-dev", "--model", "-m", help="Model to use"),
    concurrency: int = typer.Option(3, "--concurrency", "-c", help="Max concurrent requests"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output directory"),
):
    """Batch generate images from a prompts file."""
    from vlop.batch import batch_generate

    async def run():
        if not prompts_file.exists():
            console.print(f"[red]File not found: {prompts_file}[/red]")
            raise typer.Exit(1)

        prompts = [line.strip() for line in prompts_file.read_text().splitlines() if line.strip()]

        if not prompts:
            console.print("[yellow]No prompts found in file[/yellow]")
            return

        console.print(f"Processing {len(prompts)} prompts with {model}...")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Generating...", total=len(prompts))

            def on_progress(p):
                progress.update(task, completed=p.completed)

            result = await batch_generate(
                prompts=prompts,
                model=model,
                concurrency=concurrency,
                output_dir=output,
                on_progress=on_progress,
            )

        console.print(f"\n[green]Batch complete![/green]")
        console.print(f"Successful: {result.completed}/{result.total_requests}")
        console.print(f"Failed: {result.failed}")
        console.print(f"Total cost: ${result.total_cost:.2f}")
        console.print(f"Duration: {result.duration_seconds:.1f}s")

        if result.failed > 0:
            console.print("\n[yellow]Errors:[/yellow]")
            for i, err in enumerate(result.errors):
                if err:
                    console.print(f"  {i+1}: {err}")

    asyncio.run(run())


if __name__ == "__main__":
    app()
