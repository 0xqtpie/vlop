---
name: vlop
description: Video automation toolkit - generate images, videos, and pipelines via fal.ai
allowed-tools: [Bash, Read, Write]
---

# vlop - Video Automation Toolkit

Generate AI videos using fal.ai models with text-to-image-to-video pipelines.

**Always use `--enhance` flag** for optimal prompt structuring via LLM.

## When to Use

- "Generate a video of..."
- "Create an image and animate it"
- "Make a video from this prompt"
- "Animate between two frames"
- "Edit an existing image"
- "Maintain character continuity across keyframes"
- "Batch generate videos"
- "Concatenate videos together"
- "Generate video with audio"
- "Generate video from reference images"

## Prerequisites

Set the `VLOP_DIR` variable below to your vlop installation path:

```bash
VLOP_DIR="$HOME/vlop"  # <-- UPDATE THIS PATH
```

Ensure environment variables are set in `$VLOP_DIR/.env`:
```bash
FAL_KEY=your-fal-ai-key
OPENROUTER_API_KEY=your-openrouter-key  # Required for --enhance
```

## Commands

### Generate Image (text-to-image)

```bash
cd $VLOP_DIR && uv run vlop image "your prompt here" --enhance
```

**Models:** `flux-dev` (default), `flux-pro`, `nano-banana-pro`

**Options:**
- `--model, -m`: Image model to use
- `--output, -o`: Output directory
- `--seed, -s`: Random seed for reproducibility
- `--enhance, -e`: **Always use** - enhances prompt via LLM
- `--aspect-ratio, -ar`: Aspect ratio for nano-banana (16:9, 1:1, 9:16, etc.)
- `--resolution, -r`: Resolution for nano-banana (1K, 2K, 4K)
- `--image-size, -is`: Size preset for flux (landscape_16_9, square_hd, etc.)

### Edit Image (image-to-image)

Edit an existing image with a text prompt. Useful for maintaining character continuity across keyframes:

```bash
cd $VLOP_DIR && uv run vlop edit-image "change hair color to blue" /path/to/image.png --enhance
```

**Models:** `nano-banana-pro-edit` (default)

**Options:**
- `--model, -m`: Image edit model
- `--output, -o`: Output directory
- `--seed, -s`: Random seed for reproducibility
- `--enhance, -e`: **Always use** - enhances prompt via LLM
- `--aspect-ratio, -ar`: Aspect ratio (16:9, 1:1, auto, etc.)
- `--resolution, -r`: Resolution (1K, 2K, 4K)

### Generate Video (image-to-video)

```bash
cd $VLOP_DIR && uv run vlop video "motion description" /path/to/image.png --enhance
```

**Models:** `kling-26-pro` (default), `veo31-i2v`, `hailuo-02-pro`, `wan-26`, `ltx2`

**Options:**
- `--model, -m`: Video model
- `--duration, -d`: Duration in seconds
- `--output, -o`: Output directory
- `--enhance, -e`: **Always use** - enhances prompt via LLM
- `--audio, -a`: Generate native audio (for supported models)

### Reference-to-Video

Generate video using 1-3 reference images for character/style consistency:

```bash
cd $VLOP_DIR && uv run vlop ref-video "character walks through forest" ref1.png ref2.png ref3.png --enhance
```

**Models:** `veo31-ref-to-video` (default)

**Options:**
- `--model, -m`: Reference-to-video model
- `--duration, -d`: Duration in seconds (max 8)
- `--enhance, -e`: **Always use** - enhances prompt via LLM
- `--audio, -a`: Generate native audio

### Full Pipeline (text -> image -> video)

```bash
cd $VLOP_DIR && uv run vlop pipeline "a robot dancing in rain" --enhance
```

Generates image first, then animates it automatically.

**Options:**
- `--image-model`: Image model (default: flux-dev)
- `--video-model`: Video model (default: kling-26-pro)
- `--enhance, -e`: **Always use** - enhances prompt at each step

### Animate Between Existing Images

Animate between two existing images (useful when you've already generated/edited keyframes):

```bash
cd $VLOP_DIR && uv run vlop animate first.png last.png "smooth transition with flowing motion" --enhance --audio
```

**Models:** `kling-26-pro` (default), `kling-o1`, `veo31-first-last`

**Options:**
- `--model, -m`: Video model with first+last frame support
- `--duration, -d`: Duration in seconds
- `--enhance, -e`: **Always use** - enhances prompt via LLM
- `--audio, -a`: Generate native audio

### Keyframe Animation (generate + animate)

Generate two images from prompts, then animate between them:

```bash
cd $VLOP_DIR && uv run vlop keyframe "a closed flower" "a blooming flower" --enhance
```

**Models with first+last frame support:** `kling-o1` (default), `kling-26-pro`, `veo31-first-last`

This generates two images and creates a video transitioning between them.

### List Available Models

```bash
cd $VLOP_DIR && uv run vlop models
```

Filter by capability:
```bash
cd $VLOP_DIR && uv run vlop models --capability image_to_video
cd $VLOP_DIR && uv run vlop models --capability first_last_frame
cd $VLOP_DIR && uv run vlop models --capability reference_to_video
cd $VLOP_DIR && uv run vlop models --capability image_edit
```

### Check Costs

```bash
cd $VLOP_DIR && uv run vlop cost
```

### Batch Generate Images

Create a prompts file (one per line), then:
```bash
cd $VLOP_DIR && uv run vlop batch prompts.txt --concurrency 3
```

### FFmpeg Operations

**Concatenate videos:**
```bash
cd $VLOP_DIR && uv run vlop concat video1.mp4 video2.mp4 -o combined.mp4
```

**Trim video:**
```bash
cd $VLOP_DIR && uv run vlop trim input.mp4 -o clip.mp4 --start 0 --duration 3
```

**Get video info:**
```bash
cd $VLOP_DIR && uv run vlop info video.mp4
```

## Prompt Enhancement

The `--enhance` flag uses an LLM (via OpenRouter) to transform simple prompts into optimized structured JSON prompts for each model.

**Image models** get JSON with: subject, style, photography, environment, technical fields

**Video models** get model-specific JSON:
- **Veo**: Five-part formula (subject, action, scene, style, technical)
- **Kling**: Beats/timing system with time ranges
- **Sora**: Shot list with numbered scenes
- **Runway**: Timeline with frame ranges
- **LTX**: Paragraph with embedded `[CAMERA:]`, `[MOTION:]` tags
- **Hailuo**: Camera keywords array

## Model Reference

| Model | Type | Cost | Notes |
|-------|------|------|-------|
| `flux-dev` | Image | $0.025/MP | Fast, good quality |
| `flux-pro` | Image | $0.05/MP | Higher quality |
| `nano-banana-pro` | Image | $0.15/MP | Gemini-based, great text |
| `nano-banana-pro-edit` | Edit | $0.15/MP | Edit existing images, maintain continuity |
| `kling-o1` | Video | $0.112/s | **First+last frame** |
| `kling-26-pro` | Video | $0.10/s | **First+last frame**, **Native audio** |
| `veo31-i2v` | Video | $0.20/s | Google's best |
| `veo31-first-last` | Video | $0.20/s | **First+last frame** |
| `veo31-extend` | Video | $0.20/s | Extend existing videos |
| `veo31-ref-to-video` | Video | $0.20/s | **Reference images (up to 3)**, audio |
| `hailuo-02-pro` | Video | $0.15/s | #2 on benchmarks |
| `wan-26` | Video | $0.08/s | Budget option |
| `ltx2` | Video | $0.05/s | Cheapest, open source |

**Audio support:** `kling-26-pro`, `veo31-i2v`, `veo31-ref-to-video`

## Example Workflows

### Quick Video with Audio
```bash
cd $VLOP_DIR && uv run vlop video "a thunderstorm over mountains" image.png --enhance --audio --model kling-26-pro
```

### Character Consistency with References
```bash
cd $VLOP_DIR && uv run vlop ref-video "the character walks through a magical forest" char_front.png char_side.png --enhance --audio
```

### Transformation Animation
```bash
cd $VLOP_DIR && uv run vlop keyframe "a seed in soil" "a tall sunflower in bloom" --enhance
```

### Keyframe Continuity Workflow
```bash
cd $VLOP_DIR

# 1. Generate base character image
uv run vlop image "anime girl with long dark hair, determined expression" --enhance --model nano-banana-pro -o keyframes/

# 2. Edit to create pose variations (maintains character)
uv run vlop edit-image "change pose to jumping upward, arms raised" keyframes/base.png --enhance -o keyframes/
uv run vlop edit-image "landing pose, crouched, hair settling" keyframes/base.png --enhance -o keyframes/

# 3. Animate between keyframes
uv run vlop animate keyframes/frame1.png keyframes/frame2.png "dynamic upward jump motion" --enhance --audio
uv run vlop animate keyframes/frame2.png keyframes/frame3.png "graceful landing" --enhance --audio

# 4. Concatenate segments
uv run vlop concat outputs/*.mp4 -o final_sequence.mp4
```

### Multi-Shot Video
```bash
cd $VLOP_DIR

# Generate individual shots
uv run vlop pipeline "close up of eyes opening" --enhance
uv run vlop pipeline "person standing up dramatically" --enhance
uv run vlop pipeline "person walking into sunset" --enhance

# Combine them
uv run vlop concat outputs/*.mp4 -o final_sequence.mp4
```

## Adding New Models

Edit `$VLOP_DIR/config/models.yaml`:

```yaml
models:
  new-model-name:
    endpoint: "fal-ai/model-endpoint"
    capabilities:
      - image_to_video  # or text_to_image, image_edit, first_last_frame, video_extend, reference_to_video
    cost_per_unit: 0.10
    cost_unit: second  # or megapixel
    max_duration: 10
    supports_audio: true  # if model supports native audio
    default_params:
      duration: 5
```

## Python API

For programmatic use, see `$VLOP_DIR/vlop/__init__.py` for available exports:
- `generate_image`, `generate_video`, `generate_reference_video`
- `enhance_prompt`, `PromptEnhancer`
- `PipelineRunner`, `text_to_video_pipeline`, `keyframe_animation_pipeline`
