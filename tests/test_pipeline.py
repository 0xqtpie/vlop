"""Tests for pipeline module."""
import pytest

from vlop.pipeline import (
    text_to_video_pipeline,
    keyframe_animation_pipeline,
    text_to_extended_video_pipeline,
    multi_shot_pipeline,
)
from vlop.types import ModelCapability


class TestPipelineFactories:
    def test_text_to_video_pipeline(self):
        pipe = text_to_video_pipeline()

        assert pipe.name == "text-to-video"
        assert len(pipe.steps) == 2
        assert pipe.steps[0].model == "flux-dev"
        assert pipe.steps[1].model == "kling-26-pro"

    def test_text_to_video_pipeline_custom_models(self):
        pipe = text_to_video_pipeline(
            image_model="flux-pro",
            video_model="veo31-i2v",
        )

        assert pipe.steps[0].model == "flux-pro"
        assert pipe.steps[1].model == "veo31-i2v"

    def test_keyframe_animation_pipeline(self):
        pipe = keyframe_animation_pipeline()

        assert pipe.name == "keyframe-animation"
        assert len(pipe.steps) == 3
        assert pipe.steps[0].name == "generate_first_frame"
        assert pipe.steps[1].name == "generate_last_frame"
        assert pipe.steps[2].name == "animate"

    def test_keyframe_animation_pipeline_custom_prompts(self):
        pipe = keyframe_animation_pipeline(
            first_prompt="A closed flower",
            last_prompt="A blooming flower",
        )

        assert pipe.steps[0].prompt == "A closed flower"
        assert pipe.steps[1].prompt == "A blooming flower"

    def test_extended_video_pipeline(self):
        pipe = text_to_extended_video_pipeline(extensions=2)

        assert len(pipe.steps) == 4  # image + video + 2 extensions
        assert pipe.steps[0].name == "generate_image"
        assert pipe.steps[1].name == "generate_video"
        assert pipe.steps[2].name == "extend_1"
        assert pipe.steps[3].name == "extend_2"

    def test_multi_shot_pipeline(self):
        prompts = [
            "A cat sitting",
            "A cat jumping",
            "A cat landing",
        ]
        pipe = multi_shot_pipeline(prompts)

        assert pipe.name == "multi-shot"
        assert len(pipe.steps) == 6  # 3 prompts * 2 steps each
        assert pipe.steps[0].name == "image_1"
        assert pipe.steps[1].name == "video_1"
        assert pipe.steps[0].prompt == "A cat sitting"
