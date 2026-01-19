"""vlop - Video automation toolkit using fal.ai."""
from vlop.batch import BatchProcessor, BatchResult, batch_generate, batch_video_generate
from vlop.client import FalClient, GenerationError
from vlop.config import Settings, get_settings, load_models_config
from vlop.cost import CostTracker, get_tracker
from vlop.ffmpeg import FFmpeg, FFmpegError, VideoInfo
from vlop.enhance import PromptEnhancer, enhance_prompt
from vlop.generator import (
    Generator,
    generate_image,
    generate_video,
    generate_keyframe_video,
    generate_reference_video,
)
from vlop.pipeline import (
    PipelineResult,
    PipelineRunner,
    StepResult,
    keyframe_animation_pipeline,
    text_to_video_pipeline,
    text_to_extended_video_pipeline,
    multi_shot_pipeline,
)
from vlop.types import (
    BatchJob,
    CostSummary,
    GenerationRequest,
    GenerationResult,
    JobStatus,
    ModelCapability,
    ModelConfig,
    Pipeline,
    PipelineStep,
)

__version__ = "0.1.0"

__all__ = [
    # Version
    "__version__",
    # Client
    "FalClient",
    "GenerationError",
    # Config
    "Settings",
    "get_settings",
    "load_models_config",
    # Generator
    "Generator",
    "generate_image",
    "generate_video",
    "generate_keyframe_video",
    "generate_reference_video",
    # Enhance
    "PromptEnhancer",
    "enhance_prompt",
    # Pipeline
    "PipelineRunner",
    "PipelineResult",
    "StepResult",
    "text_to_video_pipeline",
    "keyframe_animation_pipeline",
    "text_to_extended_video_pipeline",
    "multi_shot_pipeline",
    # Batch
    "BatchProcessor",
    "BatchResult",
    "batch_generate",
    "batch_video_generate",
    # FFmpeg
    "FFmpeg",
    "FFmpegError",
    "VideoInfo",
    # Cost
    "CostTracker",
    "get_tracker",
    # Types
    "ModelConfig",
    "ModelCapability",
    "GenerationRequest",
    "GenerationResult",
    "Pipeline",
    "PipelineStep",
    "BatchJob",
    "JobStatus",
    "CostSummary",
]
