# vlop - Video slop automation toolkit

**Video slop automation toolkit using fal.ai** — Generate AI videos with text-to-image-to-video pipelines, batch processing, and ffmpeg integration. Use it with Claude Code (as a skill) for a seamless experience.

```
vlop pipeline "a robot dancing in the rain, cinematic lighting"
```

## Features

- **Multi-Model Support** — 13 models including Kling, Veo 3.1, FLUX, Hailuo, and more (any fal.ai model is supported)
- **Prompt Enhancement** — LLM-powered prompt optimization via OpenRouter (`--enhance` flag)
- **Text → Image → Video Pipelines** — Chain generation steps automatically
- **Image Editing** — Edit existing images while maintaining character continuity
- **First + Last Frame Animation** — Control exactly where your video starts and ends
- **Reference-to-Video** — Generate videos from 1-3 reference images for style consistency
- **Native Audio Generation** — Generate videos with AI audio (`--audio` flag)
- **Batch Processing** — Generate hundreds of videos with concurrency control
- **FFmpeg Integration** — Concatenate, trim, add audio, convert formats
- **Cost Tracking** — Monitor spending with alerts
- **Extensible** — Add new models via YAML config, no code changes
- **Claude Code Skill** — Use vlop directly from Claude Code

## Installation

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- [ffmpeg](https://ffmpeg.org/) (for video operations)
- [fal.ai](https://fal.ai/) API key
- [Claude Code](https://claude.com/code) (for a seamless experience)
- [OpenRouter API key](https://openrouter.ai/) (for prompt enhancement)

### Install

```bash
# Clone or navigate to the project
cd vlop

# Install with uv
uv pip install -e ".[dev]"

# Set your fal.ai API key
export FAL_KEY=your-api-key-here

# Verify installation (use uv run to execute in the project environment)
uv run vlop --help
```

### Environment Variables

Create a `.env` file (or export directly):

```bash
# Required
FAL_KEY=your-fal-ai-key

# Required for prompt enhancement (--enhance flag)
OPENROUTER_API_KEY=your-openrouter-key

# Optional
ENHANCE_MODEL=anthropic/claude-sonnet-4.5  # Model for prompt enhancement
OUTPUT_DIR=outputs                          # Default output directory
DEFAULT_CONCURRENCY=3                       # Parallel jobs for batch processing
COST_ALERT_THRESHOLD=10.0                   # Alert when spending exceeds (USD)
```

## Quick Start

All commands should be run from the project directory with `uv run`:

```bash
cd vlop
```

### Generate an Image

```bash
uv run vlop image "a cyberpunk cat in neon city, digital art"
```

### Animate an Image

```bash
uv run vlop video "the cat walks toward the camera" outputs/flux-dev_*.png
```

### Full Pipeline (Text → Image → Video)

```bash
uv run vlop pipeline "a samurai drawing a sword, cherry blossoms falling, cinematic"
```

### Keyframe Animation

Generate two keyframes and animate between them:

```bash
uv run vlop keyframe "a closed flower bud" "a fully bloomed rose" --video-model kling-o1
```

## CLI Reference

### `vlop image`

Generate an image from text.

```bash
vlop image "prompt" [OPTIONS]

Options:
  -m, --model TEXT        Model to use (default: flux-dev)
  -o, --output PATH       Output directory
  -s, --seed INT          Random seed for reproducibility
  -e, --enhance           Enhance prompt via LLM (recommended)
  -ar, --aspect-ratio     Aspect ratio (for nano-banana: 16:9, 1:1, 9:16, etc.)
  -r, --resolution        Resolution (for nano-banana: 1K, 2K, 4K)
  -is, --image-size       Size preset (for flux: landscape_16_9, square_hd, etc.)
```

**Example:**
```bash
vlop image "astronaut riding a horse on mars" --model flux-pro --enhance --seed 42
```

### `vlop edit-image`

Edit an existing image with a text prompt. Useful for maintaining character continuity across keyframes.

```bash
vlop edit-image "edit instructions" IMAGE_PATH [OPTIONS]

Options:
  -m, --model TEXT        Model to use (default: nano-banana-pro-edit)
  -o, --output PATH       Output directory
  -s, --seed INT          Random seed for reproducibility
  -e, --enhance           Enhance prompt via LLM (recommended)
  -ar, --aspect-ratio     Aspect ratio (auto, 16:9, 1:1, etc.)
  -r, --resolution        Resolution (1K, 2K, 4K)
```

**Example:**
```bash
vlop edit-image "change hair color to blue, add sunglasses" character.png --enhance
```

### `vlop video`

Generate a video from an image.

```bash
vlop video "prompt" IMAGE_PATH [OPTIONS]

Options:
  -m, --model TEXT      Model to use (default: kling-26-pro)
  -d, --duration INT    Duration in seconds (default: 5)
  -o, --output PATH     Output directory
  -e, --enhance         Enhance prompt via LLM (recommended)
  -a, --audio           Generate native audio (for supported models)
```

**Example:**
```bash
vlop video "the astronaut waves at the camera" image.png --model veo31-i2v --duration 8 --enhance --audio
```

### `vlop ref-video`

Generate a video from 1-3 reference images for character/style consistency.

```bash
vlop ref-video "prompt" REF1 [REF2] [REF3] [OPTIONS]

Options:
  -m, --model TEXT      Model to use (default: veo31-ref-to-video)
  -d, --duration INT    Duration in seconds (default: 8, max: 8)
  -o, --output PATH     Output directory
  -e, --enhance         Enhance prompt via LLM (recommended)
  -a, --audio           Generate native audio
```

**Example:**
```bash
vlop ref-video "character walks through a forest" char_front.png char_side.png --enhance --audio
```

### `vlop animate`

Animate between two existing images (first + last frame). Use this when you've already generated or edited your keyframe images.

```bash
vlop animate FIRST_IMAGE LAST_IMAGE "motion prompt" [OPTIONS]

Options:
  -m, --model TEXT      Model to use (default: kling-26-pro)
  -d, --duration INT    Duration in seconds (default: 5)
  -o, --output PATH     Output directory
  -e, --enhance         Enhance prompt via LLM (recommended)
  -a, --audio           Generate native audio (for supported models)
```

**Example:**
```bash
vlop animate start.png end.png "smooth transition with flowing motion" --enhance --audio
```

### `vlop pipeline`

Run a complete text → image → video pipeline.

```bash
vlop pipeline "prompt" [OPTIONS]

Options:
  -i, --image-model TEXT   Image model (default: flux-dev)
  -v, --video-model TEXT   Video model (default: kling-26-pro)
  -o, --output PATH        Output directory
  -e, --enhance            Enhance prompts via LLM at each step (recommended)
```

**Example:**
```bash
vlop pipeline "a wizard casting a spell, magical particles, fantasy art" \
  --image-model flux-pro \
  --video-model veo31-i2v \
  --enhance
```

### `vlop keyframe`

Generate video from first and last frame prompts.

```bash
vlop keyframe "first frame prompt" "last frame prompt" [OPTIONS]

Options:
  -a, --animate TEXT       Animation prompt (default: first prompt)
  -i, --image-model TEXT   Image model (default: flux-dev)
  -v, --video-model TEXT   Video model (default: kling-o1)
  -o, --output PATH        Output directory
  -e, --enhance            Enhance prompts via LLM (recommended)
  --audio                  Generate native audio (for supported models)
```

**Example:**
```bash
vlop keyframe "empty coffee cup" "full steaming coffee cup" \
  --animate "coffee being poured" \
  --video-model veo31-first-last \
  --enhance
```

### `vlop batch`

Batch generate images from a prompts file.

```bash
vlop batch PROMPTS_FILE [OPTIONS]

Options:
  -m, --model TEXT        Model to use (default: flux-dev)
  -c, --concurrency INT   Max concurrent requests (default: 3)
  -o, --output PATH       Output directory
```

**Example:**
```bash
# Create prompts.txt with one prompt per line
echo "a red apple
a green apple
a golden apple" > prompts.txt

vlop batch prompts.txt --model flux-dev --concurrency 5
```

### `vlop models`

List available models.

```bash
vlop models [OPTIONS]

Options:
  -c, --capability TEXT   Filter by capability
```

**Capabilities:** `text_to_image`, `image_edit`, `image_to_video`, `first_last_frame`, `video_extend`, `reference_to_video`

**Example:**
```bash
vlop models --capability first_last_frame
vlop models --capability image_edit
vlop models --capability reference_to_video
```

### `vlop cost`

Show cost tracking report.

```bash
vlop cost
```

### `vlop concat`

Concatenate multiple videos.

```bash
vlop concat VIDEO1 VIDEO2 ... -o OUTPUT [OPTIONS]

Options:
  -o, --output PATH     Output file (required)
  --method TEXT         Concat method: demuxer (fast) or filter (flexible)
```

**Example:**
```bash
vlop concat shot1.mp4 shot2.mp4 shot3.mp4 -o sequence.mp4
```

### `vlop trim`

Trim a video.

```bash
vlop trim VIDEO -o OUTPUT [OPTIONS]

Options:
  -o, --output PATH     Output file (required)
  -s, --start FLOAT     Start time in seconds
  -e, --end FLOAT       End time in seconds
  -d, --duration FLOAT  Duration in seconds
```

**Example:**
```bash
vlop trim input.mp4 -o clip.mp4 --start 2 --duration 3
```

### `vlop info`

Show video file information.

```bash
vlop info VIDEO
```

## Available Models

### Image Models

| Model | Endpoint | Cost | Notes |
|-------|----------|------|-------|
| `flux-dev` | fal-ai/flux/dev | $0.025/MP | Fast, good quality, default |
| `flux-pro` | fal-ai/flux-2-pro | $0.05/MP | Higher quality |
| `nano-banana-pro` | fal-ai/nano-banana-pro | $0.15/MP | Gemini-based, excellent text rendering |
| `nano-banana-pro-edit` | fal-ai/nano-banana-pro/edit | $0.15/MP | **Image editing**, character continuity |

### Video Models (Image-to-Video)

| Model | Endpoint | Cost | Duration | Features |
|-------|----------|------|----------|----------|
| `kling-o1` | fal-ai/kling-video/o1/image-to-video | $0.112/s | 10s | **First + Last frame** |
| `kling-26-pro` | fal-ai/kling-video/v2.6/pro/image-to-video | $0.10/s | 10s | **First + Last frame**, audio |
| `veo31-i2v` | fal-ai/veo3.1/image-to-video | $0.20/s | 8s | Google's best, audio |
| `veo31-first-last` | fal-ai/veo3.1/first-last-frame-to-video | $0.20/s | 8s | **First + Last frame**, audio |
| `veo31-extend` | fal-ai/veo3.1/extend-video | $0.20/s | 7s | Extend existing videos |
| `veo31-ref-to-video` | fal-ai/veo3.1/reference-to-video | $0.20/s | 8s | **Reference images (1-3)**, audio |
| `hailuo-02-pro` | fal-ai/minimax/hailuo-02/pro/image-to-video | $0.15/s | 6s | #2 on benchmarks |
| `wan-26` | fal-ai/wan/v2.2-a14b/image-to-video | $0.08/s | 5s | Budget option |
| `ltx2` | fal-ai/ltx-2/image-to-video | $0.05/s | 5s | Cheapest, open source |

Easily add new models by editing `config/models.yaml`. Any fal.ai model is supported.

## Python API

### Basic Usage

```python
import asyncio
from vlop import (
    generate_image,
    generate_video,
    generate_keyframe_video,
    generate_reference_video,
    enhance_prompt,
)

async def main():
    # Text to image
    result = await generate_image(
        "a cat wearing a tiny hat",
        model="flux-dev",
        enhance=True  # Use LLM to optimize prompt
    )
    print(f"Image saved to: {result.output_path}")
    print(f"Cost: ${result.cost:.3f}")

    # Image to video with audio
    video = await generate_video(
        prompt="the cat tips its hat",
        image_url=str(result.output_url),
        model="kling-26-pro",
        duration=5,
        enhance=True,
        generate_audio=True
    )
    print(f"Video saved to: {video.output_path}")

    # Reference-to-video (1-3 reference images)
    ref_video = await generate_reference_video(
        prompt="character walks through forest",
        reference_images=["char_front.png", "char_side.png"],
        model="veo31-ref-to-video",
        enhance=True,
        generate_audio=True
    )
    print(f"Reference video saved to: {ref_video.output_path}")

asyncio.run(main())
```

### Prompt Enhancement

```python
from vlop import enhance_prompt, PromptEnhancer

# Quick enhancement
enhanced = await enhance_prompt(
    "a cat",
    target_model="flux-dev",
    capability=ModelCapability.TEXT_TO_IMAGE
)
print(enhanced)  # Returns optimized prompt structure

# Custom enhancer with different model
enhancer = PromptEnhancer(
    api_key="your-openrouter-key",
    model="anthropic/claude-sonnet-4.5"
)
enhanced = await enhancer.enhance("a dancing robot", "kling-26-pro")
```

### Pipelines

```python
import asyncio
from vlop import PipelineRunner, text_to_video_pipeline, keyframe_animation_pipeline

async def main():
    runner = PipelineRunner()

    # Text → Image → Video pipeline
    pipe = text_to_video_pipeline(
        image_model="flux-dev",
        video_model="kling-26-pro"
    )
    result = await runner.run(pipe, "a rocket launching into space")

    if result.succeeded:
        print(f"Final video: {result.final_output.output_path}")
        print(f"Total cost: ${result.total_cost:.2f}")

    # Keyframe animation pipeline
    keyframe_pipe = keyframe_animation_pipeline(
        image_model="flux-dev",
        video_model="kling-o1",
        first_prompt="sunrise over mountains",
        last_prompt="sunset over mountains"
    )
    result = await runner.run(keyframe_pipe, "timelapse of the day")

asyncio.run(main())
```

### Batch Processing

```python
import asyncio
from vlop import batch_generate, BatchProcessor
from vlop.pipeline import text_to_video_pipeline

async def main():
    # Batch image generation
    prompts = [
        "a red sports car",
        "a blue sports car",
        "a green sports car",
    ]

    result = await batch_generate(
        prompts=prompts,
        model="flux-dev",
        concurrency=3
    )

    print(f"Generated {result.completed}/{result.total_requests} images")
    print(f"Total cost: ${result.total_cost:.2f}")

    # Batch pipeline processing
    processor = BatchProcessor(max_concurrency=2)
    pipeline = text_to_video_pipeline()

    results = await processor.process_pipelines([
        (pipeline, "a dancing robot"),
        (pipeline, "a flying car"),
        (pipeline, "a talking dog"),
    ])

asyncio.run(main())
```

### FFmpeg Operations

```python
import asyncio
from pathlib import Path
from vlop import FFmpeg

async def main():
    ffmpeg = FFmpeg()

    # Get video info
    info = await ffmpeg.probe(Path("video.mp4"))
    print(f"Duration: {info.duration}s, Resolution: {info.width}x{info.height}")

    # Concatenate videos
    await ffmpeg.concatenate(
        [Path("v1.mp4"), Path("v2.mp4"), Path("v3.mp4")],
        Path("combined.mp4")
    )

    # Trim video
    await ffmpeg.trim(
        Path("input.mp4"),
        Path("clip.mp4"),
        start=5,
        duration=10
    )

    # Add audio
    await ffmpeg.add_audio(
        Path("video.mp4"),
        Path("music.mp3"),
        Path("with_audio.mp4")
    )

    # Speed up video
    await ffmpeg.speed_up(
        Path("input.mp4"),
        Path("fast.mp4"),
        factor=2.0
    )

asyncio.run(main())
```

### Cost Tracking

```python
from vlop import get_tracker

tracker = get_tracker()

# View current costs
print(tracker.report())

# Get today's spending
print(f"Today: ${tracker.get_today_cost():.2f}")

# Set up alerts
def alert_handler(current, threshold):
    print(f"WARNING: Spent ${current:.2f}, exceeds ${threshold:.2f} threshold!")

tracker.on_alert = alert_handler
```

## Configuration

### Adding New Models

Edit `config/models.yaml`:

```yaml
models:
  my-new-model:
    endpoint: "fal-ai/new-model-endpoint"
    capabilities:
      - image_to_video  # text_to_image, image_edit, first_last_frame, video_extend, reference_to_video
    cost_per_unit: 0.10
    cost_unit: second   # or megapixel
    max_duration: 10    # for video models
    supports_audio: true
    default_params:
      duration: 5
      # model-specific defaults
```

No code changes required — the model is immediately available.

### Custom Pipelines

```python
from vlop import Pipeline, PipelineStep, PipelineRunner

# Define custom pipeline
my_pipeline = Pipeline(
    name="triple-shot",
    description="Generate 3 connected shots",
    steps=[
        PipelineStep(name="shot1_image", model="flux-dev", prompt="wide shot of a city"),
        PipelineStep(name="shot1_video", model="kling-26-pro"),
        PipelineStep(name="shot2_image", model="flux-dev", prompt="medium shot of a person"),
        PipelineStep(name="shot2_video", model="kling-26-pro"),
        PipelineStep(name="shot3_image", model="flux-dev", prompt="close up of eyes"),
        PipelineStep(name="shot3_video", model="kling-26-pro"),
    ]
)

runner = PipelineRunner()
result = await runner.run(my_pipeline, "cinematic sequence")
```

## Claude Code Integration

vlop includes a Claude Code skill for seamless AI assistant integration.

### Install the Skill

Copy the skill to your Claude Code skills directory:

```bash
mkdir -p ~/.claude/skills/vlop
cp .claude/skills/vlop/SKILL.md ~/.claude/skills/vlop/
```

Then update the `VLOP_DIR` variable in the skill to point to your vlop installation.

### Using with Claude Code

Once installed, you can use natural language:

```
You: Generate a video of a cat playing piano in a jazz club

Claude: I'll use vlop to create this video...
        [runs vlop pipeline command]
```

Trigger phrases:
- "Generate a video of..."
- "Create an image and animate it"
- "Make a meme video"
- "Animate between two frames"

## Project Structure

```
vlop/
├── .claude/
│   └── skills/
│       └── vlop/
│           └── SKILL.md   # Claude Code skill
├── config/
│   └── models.yaml        # Model registry (add new models here)
├── vlop/
│   ├── __init__.py        # Public API exports
│   ├── types.py           # Pydantic models
│   ├── config.py          # Settings and config loading
│   ├── client.py          # fal.ai client wrapper
│   ├── generator.py       # Core generation logic
│   ├── enhance.py         # LLM prompt enhancement
│   ├── pipeline.py        # Multi-step pipelines
│   ├── batch.py           # Batch processing
│   ├── ffmpeg.py          # FFmpeg operations
│   ├── cost.py            # Cost tracking
│   └── cli.py             # CLI interface
├── tests/                 # Test suite
├── outputs/               # Generated content (gitignored)
├── pyproject.toml
└── README.md
```

## Development

### Running Tests

```bash
uv run pytest tests/ -v
```

### Code Formatting

```bash
uv run ruff check vlop/
uv run ruff format vlop/
```

## Troubleshooting

### "FAL_KEY environment variable required"

Set your fal.ai API key:
```bash
export FAL_KEY=your-key-here
```

Or create a `.env` file in the project root.

### "FFmpeg not found"

Install ffmpeg:
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
choco install ffmpeg
```

### Generation timeout

Increase the timeout for slow models:
```python
result = await client.generate(
    endpoint,
    arguments,
    timeout=600.0  # 10 minutes
)
```

### Rate limiting

Reduce concurrency for batch operations:
```bash
vlop batch prompts.txt --concurrency 2
```

## License

MIT

## Links

- [fal.ai Documentation](https://docs.fal.ai/)
- [fal.ai Model Explorer](https://fal.ai/models)
- [FLUX Models](https://fal.ai/flux)
- [Kling Video](https://fal.ai/models/fal-ai/kling-video)
- [Veo 3.1](https://fal.ai/models/fal-ai/veo3.1)
