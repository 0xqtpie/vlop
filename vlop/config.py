"""Configuration management for vlop."""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from vlop.types import ModelCapability, ModelConfig


class Settings(BaseSettings):
    """Application settings from environment."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    fal_key: str = Field(default="", description="fal.ai API key")
    openrouter_api_key: str = Field(default="", description="OpenRouter API key for prompt enhancement")
    enhance_model: str = Field(default="anthropic/claude-sonnet-4.5", description="Model for prompt enhancement")
    output_dir: Path = Field(default=Path("outputs"))
    default_concurrency: int = Field(default=3)
    cost_alert_threshold: float = Field(default=10.0)  # USD


def load_models_config(config_path: Path | None = None) -> dict[str, ModelConfig]:
    """Load model configurations from YAML."""
    if config_path is None:
        # Look for config relative to package
        config_path = Path(__file__).parent.parent / "config" / "models.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Models config not found: {config_path}")

    with open(config_path) as f:
        raw = yaml.safe_load(f)

    models = {}
    for name, data in raw.get("models", {}).items():
        # Convert capability strings to enums
        caps = [ModelCapability(c) for c in data.pop("capabilities", [])]
        models[name] = ModelConfig(name=name, capabilities=caps, **data)

    return models


_settings: Settings | None = None


def get_settings() -> Settings:
    """Get application settings (cached)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
