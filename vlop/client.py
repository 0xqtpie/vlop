"""fal.ai client wrapper with retries and error handling."""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import fal_client


@dataclass
class QueueStatus:
    """Status update from queue."""
    position: int | None = None
    status: str = "unknown"
    logs: list[str] | None = None


class GenerationError(Exception):
    """Error during content generation."""
    pass


class FalClient:
    """Wrapper around fal_client with better async handling."""

    def __init__(self, api_key: str | None = None):
        """Initialize client with API key."""
        if api_key:
            os.environ["FAL_KEY"] = api_key

        # Try to load from settings if not in environment
        if not os.environ.get("FAL_KEY"):
            from vlop.config import get_settings
            settings = get_settings()
            if settings.fal_key:
                os.environ["FAL_KEY"] = settings.fal_key

        if not os.environ.get("FAL_KEY"):
            raise ValueError("FAL_KEY environment variable required")

    async def generate(
        self,
        endpoint: str,
        arguments: dict[str, Any],
        on_status: Callable[[QueueStatus], None] | None = None,
        timeout: float = 300.0,
    ) -> dict[str, Any]:
        """
        Generate content using a fal model.

        Args:
            endpoint: Model endpoint (e.g., "fal-ai/flux/dev")
            arguments: Model-specific arguments
            on_status: Callback for queue status updates
            timeout: Maximum wait time in seconds

        Returns:
            Model output dictionary
        """
        def handle_update(update):
            if on_status and hasattr(update, "status"):
                on_status(QueueStatus(
                    status=update.status,
                    position=getattr(update, "position", None),
                    logs=getattr(update, "logs", None),
                ))

        try:
            result = await asyncio.wait_for(
                fal_client.subscribe_async(
                    endpoint,
                    arguments=arguments,
                    with_logs=True,
                    on_queue_update=handle_update,
                ),
                timeout=timeout,
            )
            return result
        except asyncio.TimeoutError:
            raise TimeoutError(f"Generation timed out after {timeout}s")
        except Exception as e:
            raise GenerationError(f"fal.ai error: {e}") from e

    async def submit(
        self,
        endpoint: str,
        arguments: dict[str, Any],
    ) -> str:
        """
        Submit a job and return the request ID without waiting.

        Returns:
            Request ID for later retrieval
        """
        handler = await fal_client.submit_async(endpoint, arguments=arguments)
        return handler.request_id

    def upload_file(self, path: Path | str) -> str:
        """Upload file to fal CDN and return URL."""
        return fal_client.upload_file(str(path))

    def encode_file(self, path: Path | str) -> str:
        """Encode file as data URI (in-memory, no upload)."""
        return fal_client.encode_file(str(path))
