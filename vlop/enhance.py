"""Prompt enhancement using LLM via OpenRouter."""
from __future__ import annotations

import httpx

from vlop.config import get_settings
from vlop.types import ModelCapability


# JSON schema for image prompts (based on nano-banana-pro / flux patterns)
IMAGE_JSON_SCHEMA = """{
  "subject": {
    "description": "main subject description",
    "details": "specific visual details",
    "expression": "facial expression or mood (if applicable)",
    "clothing": "clothing/covering description (if applicable)"
  },
  "style": {
    "art_style": "artistic style (photorealistic, anime, digital art, etc.)",
    "aesthetic": "overall aesthetic (cinematic, vintage, modern, etc.)"
  },
  "photography": {
    "shot_type": "close-up, medium shot, wide shot, etc.",
    "camera_angle": "eye level, low angle, high angle, etc.",
    "lighting": "lighting setup and mood",
    "lens": "lens type if relevant (35mm, macro, etc.)"
  },
  "environment": {
    "setting": "location/background description",
    "atmosphere": "mood and atmosphere",
    "time": "time of day if relevant"
  },
  "technical": {
    "quality": "quality descriptors (4K, highly detailed, etc.)",
    "texture": "texture and material details"
  }
}"""

# Model-specific JSON schemas for VIDEO models
VIDEO_JSON_SCHEMAS = {
    "veo": """{
  "prompt": {
    "subject": "detailed subject description",
    "action": "specific action/movement description",
    "scene": "environment/setting description",
    "style": "visual style and aesthetic",
    "technical": "quality descriptors (4K, 24fps, etc.)"
  },
  "parameters": {
    "camera_motion": ["camera movement 1", "camera movement 2"],
    "audio": {
      "dialogue": "spoken dialogue in quotes (optional)",
      "ambient": "ambient sound description"
    }
  }
}""",

    "kling": """{
  "prompt": {
    "beats": [
      {"time": "0:00-0:02", "description": "action/state for this time range"},
      {"time": "0:02-0:04", "description": "next action/state"},
      {"time": "0:04-0:06", "description": "following action/state"}
    ]
  },
  "parameters": {
    "motion_scale": 5,
    "camera": {
      "preset": "orbit|zoom|pan|tilt|crane|dolly|handheld|static",
      "direction": "movement direction"
    },
    "negative_prompt": "elements to avoid"
  }
}""",

    "sora": """{
  "scenes": [
    {
      "shot": 1,
      "duration": 3,
      "description": "scene description",
      "camera": "camera movement",
      "audio": "sound description"
    },
    {
      "shot": 2,
      "duration": 4,
      "description": "next scene description",
      "camera": "camera movement",
      "audio": "sound description"
    }
  ],
  "parameters": {
    "style": "overall visual style",
    "transitions": "cut|dissolve|continuous"
  }
}""",

    "runway": """{
  "timeline": [
    {
      "frame_range": [0, 24],
      "keyframe": {
        "subject": "subject state/action",
        "environment": "environment description",
        "lighting": "lighting description"
      }
    },
    {
      "frame_range": [24, 72],
      "keyframe": {
        "subject": "evolved subject state",
        "environment": "environment changes",
        "lighting": "lighting changes"
      }
    }
  ],
  "parameters": {
    "keyframe_mode": "precise|smooth|dynamic",
    "camera_path": {
      "type": "static|orbit|dolly|custom",
      "direction": "movement direction"
    }
  }
}""",

    "wan": """{
  "prompt": {
    "primary_expert": "anime|realistic|artistic|motion",
    "content": {
      "subject": "detailed subject description",
      "action": "action/movement description",
      "environment": "setting description",
      "style_tokens": ["style keyword 1", "style keyword 2"]
    }
  },
  "parameters": {
    "style_strength": 0.8,
    "motion_intensity": "low|medium|high",
    "expert_weights": {
      "anime": 0.9,
      "realistic": 0.1
    }
  }
}""",

    "seedance": """{
  "layers": {
    "subject": {
      "description": "detailed subject description",
      "body_type": "body type if applicable",
      "face_visible": true
    },
    "motion": {
      "style": "movement/dance style",
      "intensity": "low|medium|high",
      "timing_markers": [
        {"beat": 1, "pose": "pose/action description"},
        {"beat": 2, "pose": "next pose/action"}
      ]
    },
    "environment": {
      "setting": "location description",
      "lighting": "lighting setup",
      "floor": "floor/ground description"
    },
    "style": {
      "aesthetic": "visual aesthetic",
      "color_grade": "color grading description",
      "camera_style": "camera movement style"
    }
  },
  "audio_sync": {
    "bpm": 120,
    "beat_alignment": "on-beat|off-beat|syncopated"
  }
}""",

    "ltx": """{
  "prompt": {
    "paragraph": "flowing paragraph description with embedded tags",
    "control_tags": {
      "camera": "camera movement instruction",
      "motion": "subject motion descriptor",
      "audio": "sound design notes",
      "duration": "segment timing"
    }
  },
  "parameters": {
    "control_type": "canny|depth|pose|none",
    "control_strength": 0.7
  }
}""",

    "hailuo": """{
  "prompt": {
    "description": "main scene description",
    "camera_keywords": ["camera movement 1", "camera movement 2"],
    "movement": "overall movement style",
    "style": "visual style description"
  },
  "parameters": {
    "mode": "standard|fast"
  }
}""",

    "default": """{
  "prompt": {
    "subject": "detailed subject description",
    "action": "specific action/movement",
    "scene": "environment/setting",
    "style": "visual style and aesthetic",
    "camera": "camera movement/framing"
  },
  "parameters": {
    "lighting": "lighting description",
    "technical": "quality descriptors"
  }
}"""
}

# Model-specific guidelines for VIDEO models
VIDEO_MODEL_GUIDELINES = {
    "veo": """Veo 3.1 Prompting Guidelines:
- Five-part formula: [SUBJECT] + [ACTION] + [SCENE] + [STYLE] + [TECHNICAL]
- Front-load the subject - Veo prioritizes first descriptors
- Use cinematic vocabulary: dolly, crane, rack focus
- Specify audio explicitly with dialogue in quotes
- Camera_motion supports arrays of movements""",

    "kling": """Kling 2.5/2.6 Prompting Guidelines:
- Use beats/timing system with time ranges (0:00-0:02, etc.)
- Motion scale 1-3 for subtle, 4-6 for natural, 7-10 for dynamic
- Camera presets: orbit, zoom, pan, tilt, crane, dolly, handheld, static
- Always include negative_prompt for quality control""",

    "sora": """Sora 2/Pro Prompting Guidelines:
- Shot-list structure with numbered scenes
- Include duration per shot and total duration
- Specify transitions: cut, dissolve, or continuous
- Reference previous shots for consistency ("Same character as Shot 2")""",

    "runway": """Runway Gen-4/4.5 Prompting Guidelines:
- Timeline array with frame ranges (at 24fps)
- Keyframe modes: precise, smooth, or dynamic
- Define keyframes at key moments, let interpolation work between
- Camera path can be static, orbit, dolly, or custom with points""",

    "wan": """Wan 2.1-2.6 Prompting Guidelines:
- MoE architecture - specify primary_expert: anime, realistic, artistic, motion
- Use style_tokens with established anime/art terms (sakuga, cel shaded, etc.)
- Balance expert_weights for nuanced output
- motion_intensity: low, medium, high""",

    "seedance": """Seedance 1.5 Pro Prompting Guidelines:
- Four-layer structure: subject, motion, environment, style
- Use timing_markers with beat numbers and poses
- Dance vocabulary: arabesque, pirouette, popping, locking, etc.
- Include bpm and beat_alignment for audio sync""",

    "ltx": """LTX-2 Prompting Guidelines:
- Paragraph format with embedded control tags
- Tags: [CAMERA: ...], [MOTION: ...], [AUDIO: ...], [DURATION: ...]
- Control types: canny (edges), depth (3D), pose (human), none
- Good for local/ComfyUI workflows""",

    "hailuo": """Hailuo 2.3 Prompting Guidelines:
- Extensive camera keyword vocabulary
- Movement: pan, tilt, dolly, crane, orbit, steadicam
- Framing: ECU, CU, MS, FS, WS, EWS
- Techniques: rack focus, dutch angle, OTS, POV
- Fast mode for rapid iteration""",

    "default": """General Video AI Prompting Guidelines:
- Lead with camera/shot composition
- Use concrete, action-based language
- One scene, one primary action per clip
- Specify lighting and material details
- Use present tense for actions"""
}

# Model-specific guidelines for IMAGE models
IMAGE_MODEL_GUIDELINES = {
    "flux": """FLUX Image Prompting Guidelines:
- Be highly descriptive with visual details
- Specify art style, lighting, composition
- Include material and texture descriptions
- Use photography/cinematography terminology
- Works well with structured JSON prompts""",

    "nano": """Nano Banana Pro Prompting Guidelines:
- Excellent with structured JSON prompts
- Highly detailed subject descriptions work best
- Specify photography style explicitly
- Include clothing, accessories, and environment details
- Great for portrait and character work""",

    "default": """General Image AI Prompting Guidelines:
- Be specific about visual details
- Describe style, lighting, and composition
- Include quality descriptors (4K, detailed, etc.)
- Specify camera angle and framing"""
}

# System prompt for IMAGE enhancement (outputs JSON)
IMAGE_SYSTEM_PROMPT = """You are an expert image AI prompt engineer. Transform the user's simple prompt into a structured JSON prompt optimized for {model_name}.

{model_guidelines}

Output a JSON object following this schema:
{json_schema}

Rules:
- Fill in ALL relevant fields based on the user's intent
- Use descriptive, specific language
- Include quality and technical details
- Omit fields that don't apply (don't include empty strings)
- Output ONLY valid JSON, no markdown code blocks, no explanations

The JSON will be converted to a prompt string for the model."""

# System prompt for VIDEO enhancement (outputs JSON)
VIDEO_SYSTEM_PROMPT = """You are an expert video AI prompt engineer. Transform the user's simple prompt into a structured JSON prompt optimized for {model_name}.

{model_guidelines}

Capability context: This prompt is for {capability_description}.

Output a JSON object following this model-specific schema:
{json_schema}

Rules:
- Fill in ALL relevant fields based on the user's intent
- Use cinematic, action-oriented language
- Be specific about camera movements and timing
- Include lighting and atmosphere details
- Omit fields that don't apply (don't include empty strings)
- Output ONLY valid JSON, no markdown code blocks, no explanations

The JSON will be used to guide the video generation."""


class PromptEnhancer:
    """Enhance prompts using LLM via OpenRouter."""

    ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
    DEFAULT_MODEL = "anthropic/claude-sonnet-4.5"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ):
        """Initialize enhancer with OpenRouter credentials."""
        settings = get_settings()
        self.api_key = api_key or settings.openrouter_api_key
        self.model = model or settings.enhance_model or self.DEFAULT_MODEL

        if not self.api_key:
            raise ValueError(
                "OpenRouter API key required. Set OPENROUTER_API_KEY environment variable."
            )

    async def enhance(
        self,
        prompt: str,
        target_model: str,
        capability: ModelCapability | None = None,
    ) -> str:
        """
        Enhance prompt for specific model and capability.

        Args:
            prompt: User's original prompt
            target_model: Target generation model (e.g., "veo31-i2v", "flux-dev")
            capability: Model capability context (optional, inferred from model)

        Returns:
            Enhanced prompt as raw JSON string optimized for the target model
        """
        is_image_model = capability == ModelCapability.TEXT_TO_IMAGE
        system_prompt = self._build_system_prompt(target_model, capability, is_image_model)

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.ENDPOINT,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "HTTP-Referer": "https://github.com/vlop",
                    "X-Title": "vlop",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    "max_tokens": 1500,
                    "temperature": 0.7,
                },
            )
            response.raise_for_status()
            result = response.json()

        enhanced = result["choices"][0]["message"]["content"].strip()

        # Clean up potential markdown code blocks and return raw JSON
        return self._clean_json_response(enhanced)

    def _build_system_prompt(
        self,
        target_model: str,
        capability: ModelCapability | None,
        is_image_model: bool,
    ) -> str:
        """Build system prompt with model-specific guidelines and schema."""
        model_lower = target_model.lower()

        if is_image_model:
            # Image model - use image JSON schema
            guidelines = IMAGE_MODEL_GUIDELINES["default"]
            for family, family_guidelines in IMAGE_MODEL_GUIDELINES.items():
                if family != "default" and family in model_lower:
                    guidelines = family_guidelines
                    break

            return IMAGE_SYSTEM_PROMPT.format(
                model_name=target_model,
                model_guidelines=guidelines,
                json_schema=IMAGE_JSON_SCHEMA,
            )
        else:
            # Video model - use model-specific JSON schema
            guidelines = VIDEO_MODEL_GUIDELINES["default"]
            json_schema = VIDEO_JSON_SCHEMAS["default"]

            for family in VIDEO_MODEL_GUIDELINES.keys():
                if family != "default" and family in model_lower:
                    guidelines = VIDEO_MODEL_GUIDELINES[family]
                    json_schema = VIDEO_JSON_SCHEMAS.get(family, VIDEO_JSON_SCHEMAS["default"])
                    break

            # Determine capability description
            capability_desc = "general content generation"
            if capability:
                capability_map = {
                    ModelCapability.TEXT_TO_IMAGE: "text-to-image generation",
                    ModelCapability.IMAGE_TO_VIDEO: "image-to-video animation",
                    ModelCapability.FIRST_LAST_FRAME: "first and last frame keyframe animation",
                    ModelCapability.VIDEO_EXTEND: "video extension/continuation",
                    ModelCapability.TEXT_TO_VIDEO: "direct text-to-video generation",
                    ModelCapability.REFERENCE_TO_VIDEO: "reference image guided video generation",
                }
                capability_desc = capability_map.get(capability, capability_desc)

            return VIDEO_SYSTEM_PROMPT.format(
                model_name=target_model,
                model_guidelines=guidelines,
                json_schema=json_schema,
                capability_description=capability_desc,
            )

    def _clean_json_response(self, json_str: str) -> str:
        """Clean up potential markdown code blocks from LLM response."""
        json_str = json_str.strip()
        if json_str.startswith("```json"):
            json_str = json_str[7:]
        if json_str.startswith("```"):
            json_str = json_str[3:]
        if json_str.endswith("```"):
            json_str = json_str[:-3]
        return json_str.strip()


# Convenience function
async def enhance_prompt(
    prompt: str,
    target_model: str,
    capability: ModelCapability | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> str:
    """
    Convenience function to enhance a prompt.

    Args:
        prompt: User's original prompt
        target_model: Target generation model
        capability: Model capability context (optional)
        api_key: OpenRouter API key (optional, uses env var)
        model: Enhancement LLM model (optional, uses default)

    Returns:
        Enhanced prompt as raw JSON string optimized for the target model
    """
    enhancer = PromptEnhancer(api_key=api_key, model=model)
    return await enhancer.enhance(prompt, target_model, capability)
