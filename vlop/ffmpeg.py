"""FFmpeg operations for video processing."""
from __future__ import annotations

import asyncio
import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass
class VideoInfo:
    """Information about a video file."""
    path: Path
    duration: float
    width: int
    height: int
    fps: float
    codec: str
    has_audio: bool
    file_size: int


class FFmpegError(Exception):
    """Error during FFmpeg operation."""
    pass


class FFmpeg:
    """FFmpeg operations wrapper."""

    def __init__(self, ffmpeg_path: str = "ffmpeg", ffprobe_path: str = "ffprobe"):
        self.ffmpeg = ffmpeg_path
        self.ffprobe = ffprobe_path
        self._verify_installation()

    def _verify_installation(self):
        """Check that ffmpeg is available."""
        try:
            subprocess.run(
                [self.ffmpeg, "-version"],
                capture_output=True,
                check=True,
            )
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            raise FFmpegError(f"FFmpeg not found: {e}")

    async def probe(self, video_path: Path) -> VideoInfo:
        """Get video information using ffprobe."""
        cmd = [
            self.ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(video_path),
        ]

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            raise FFmpegError(f"ffprobe failed: {stderr.decode()}")

        data = json.loads(stdout.decode())

        # Find video stream
        video_stream = None
        has_audio = False
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                video_stream = stream
            elif stream.get("codec_type") == "audio":
                has_audio = True

        if not video_stream:
            raise FFmpegError(f"No video stream found in {video_path}")

        # Parse fps from r_frame_rate (e.g., "30/1" or "24000/1001")
        fps_str = video_stream.get("r_frame_rate", "30/1")
        fps_parts = fps_str.split("/")
        fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else 30.0

        return VideoInfo(
            path=video_path,
            duration=float(data.get("format", {}).get("duration", 0)),
            width=int(video_stream.get("width", 0)),
            height=int(video_stream.get("height", 0)),
            fps=fps,
            codec=video_stream.get("codec_name", "unknown"),
            has_audio=has_audio,
            file_size=int(data.get("format", {}).get("size", 0)),
        )

    async def concatenate(
        self,
        videos: list[Path],
        output: Path,
        method: Literal["demuxer", "filter"] = "demuxer",
        reencode: bool = False,
    ) -> Path:
        """
        Concatenate multiple videos.

        Args:
            videos: List of video paths to join
            output: Output file path
            method: "demuxer" (fast, same codec) or "filter" (flexible, reencodes)
            reencode: Force re-encoding even with demuxer method
        """
        if not videos:
            raise FFmpegError("No videos to concatenate")

        if len(videos) == 1:
            # Just copy the single video
            import shutil
            shutil.copy(videos[0], output)
            return output

        if method == "demuxer" and not reencode:
            return await self._concat_demuxer(videos, output)
        else:
            return await self._concat_filter(videos, output)

    async def _concat_demuxer(self, videos: list[Path], output: Path) -> Path:
        """Concatenate using demuxer (fast, no re-encoding)."""
        # Create concat file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            for video in videos:
                # Escape single quotes in path
                escaped_path = str(video.absolute()).replace("'", "'\\''")
                f.write(f"file '{escaped_path}'\n")
            concat_file = Path(f.name)

        try:
            cmd = [
                self.ffmpeg,
                "-y",  # Overwrite
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-c", "copy",
                str(output),
            ]

            await self._run_ffmpeg(cmd)
            return output
        finally:
            concat_file.unlink(missing_ok=True)

    async def _concat_filter(self, videos: list[Path], output: Path) -> Path:
        """Concatenate using filter (handles different codecs)."""
        inputs = []
        for video in videos:
            inputs.extend(["-i", str(video)])

        # Check if videos have audio
        has_audio = False
        try:
            info = await self.probe(videos[0])
            has_audio = info.has_audio
        except Exception:
            pass

        # Build filter complex
        if has_audio:
            filter_parts = []
            for i in range(len(videos)):
                filter_parts.append(f"[{i}:v][{i}:a]")
            filter_complex = "".join(filter_parts) + f"concat=n={len(videos)}:v=1:a=1[outv][outa]"

            cmd = [
                self.ffmpeg,
                "-y",
                *inputs,
                "-filter_complex", filter_complex,
                "-map", "[outv]",
                "-map", "[outa]",
                str(output),
            ]
        else:
            # Video only
            filter_parts = [f"[{i}:v]" for i in range(len(videos))]
            filter_complex = "".join(filter_parts) + f"concat=n={len(videos)}:v=1:a=0[outv]"

            cmd = [
                self.ffmpeg,
                "-y",
                *inputs,
                "-filter_complex", filter_complex,
                "-map", "[outv]",
                str(output),
            ]

        await self._run_ffmpeg(cmd)
        return output

    async def trim(
        self,
        video: Path,
        output: Path,
        start: float | None = None,
        end: float | None = None,
        duration: float | None = None,
    ) -> Path:
        """
        Trim a video.

        Args:
            video: Input video path
            output: Output file path
            start: Start time in seconds
            end: End time in seconds
            duration: Duration from start (alternative to end)
        """
        cmd = [self.ffmpeg, "-y"]

        if start is not None:
            cmd.extend(["-ss", str(start)])

        cmd.extend(["-i", str(video)])

        if end is not None:
            cmd.extend(["-to", str(end)])
        elif duration is not None:
            cmd.extend(["-t", str(duration)])

        cmd.extend(["-c", "copy", str(output)])

        await self._run_ffmpeg(cmd)
        return output

    async def add_audio(
        self,
        video: Path,
        audio: Path,
        output: Path,
        replace: bool = True,
        volume: float = 1.0,
    ) -> Path:
        """
        Add audio track to video.

        Args:
            video: Input video path
            audio: Audio file path
            output: Output file path
            replace: Replace existing audio (True) or mix (False)
            volume: Audio volume multiplier
        """
        cmd = [
            self.ffmpeg,
            "-y",
            "-i", str(video),
            "-i", str(audio),
        ]

        if replace:
            filters = []
            if volume != 1.0:
                filters.append(f"volume={volume}")

            cmd.extend([
                "-map", "0:v",
                "-map", "1:a",
                "-c:v", "copy",
                "-shortest",
            ])

            if filters:
                cmd.extend(["-af", ",".join(filters)])
        else:
            # Mix audio streams
            vol_filter = f"volume={volume}" if volume != 1.0 else ""
            if vol_filter:
                filter_complex = f"[1:a]{vol_filter}[aud];[0:a][aud]amix=inputs=2:duration=shortest[a]"
            else:
                filter_complex = "[0:a][1:a]amix=inputs=2:duration=shortest[a]"

            cmd.extend([
                "-filter_complex", filter_complex,
                "-map", "0:v",
                "-map", "[a]",
                "-c:v", "copy",
            ])

        cmd.append(str(output))

        await self._run_ffmpeg(cmd)
        return output

    async def convert(
        self,
        video: Path,
        output: Path,
        codec: str | None = None,
        resolution: tuple[int, int] | None = None,
        fps: float | None = None,
        crf: int | None = None,
    ) -> Path:
        """
        Convert video format/codec.

        Args:
            video: Input video path
            output: Output file path (extension determines format)
            codec: Video codec (e.g., "libx264", "libx265")
            resolution: Target resolution (width, height)
            fps: Target frame rate
            crf: Constant rate factor for quality (lower = better, 18-28 typical)
        """
        cmd = [self.ffmpeg, "-y", "-i", str(video)]

        filters = []

        if codec:
            cmd.extend(["-c:v", codec])

        if resolution:
            filters.append(f"scale={resolution[0]}:{resolution[1]}")

        if fps:
            filters.append(f"fps={fps}")

        if filters:
            cmd.extend(["-vf", ",".join(filters)])

        if crf is not None:
            cmd.extend(["-crf", str(crf)])

        cmd.append(str(output))

        await self._run_ffmpeg(cmd)
        return output

    async def extract_frames(
        self,
        video: Path,
        output_dir: Path,
        fps: float | None = None,
        pattern: str = "frame_%04d.png",
    ) -> list[Path]:
        """Extract frames from video."""
        output_dir.mkdir(parents=True, exist_ok=True)

        cmd = [self.ffmpeg, "-y", "-i", str(video)]

        if fps:
            cmd.extend(["-vf", f"fps={fps}"])

        cmd.append(str(output_dir / pattern))

        await self._run_ffmpeg(cmd)

        # Return extracted frames
        return sorted(output_dir.glob("frame_*.png"))

    async def create_video_from_images(
        self,
        images: list[Path],
        output: Path,
        fps: float = 24,
        codec: str = "libx264",
    ) -> Path:
        """Create video from a sequence of images."""
        # Create concat file for images
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            frame_duration = 1 / fps
            for img in images:
                escaped_path = str(img.absolute()).replace("'", "'\\''")
                f.write(f"file '{escaped_path}'\n")
                f.write(f"duration {frame_duration}\n")
            # Repeat last frame to fix duration
            if images:
                f.write(f"file '{str(images[-1].absolute())}'\n")
            concat_file = Path(f.name)

        try:
            cmd = [
                self.ffmpeg,
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-c:v", codec,
                "-pix_fmt", "yuv420p",
                "-r", str(fps),
                str(output),
            ]

            await self._run_ffmpeg(cmd)
            return output
        finally:
            concat_file.unlink(missing_ok=True)

    async def loop_video(
        self,
        video: Path,
        output: Path,
        count: int = 2,
    ) -> Path:
        """Loop a video N times."""
        cmd = [
            self.ffmpeg,
            "-y",
            "-stream_loop", str(count - 1),
            "-i", str(video),
            "-c", "copy",
            str(output),
        ]

        await self._run_ffmpeg(cmd)
        return output

    async def reverse_video(
        self,
        video: Path,
        output: Path,
    ) -> Path:
        """Reverse a video."""
        cmd = [
            self.ffmpeg,
            "-y",
            "-i", str(video),
            "-vf", "reverse",
            "-af", "areverse",
            str(output),
        ]

        await self._run_ffmpeg(cmd)
        return output

    async def speed_up(
        self,
        video: Path,
        output: Path,
        factor: float = 2.0,
    ) -> Path:
        """Speed up video by a factor."""
        # setpts for video, atempo for audio (atempo only supports 0.5-2.0)
        video_filter = f"setpts={1/factor}*PTS"

        # Chain atempo filters for larger speedups
        audio_filters = []
        remaining = factor
        while remaining > 2.0:
            audio_filters.append("atempo=2.0")
            remaining /= 2.0
        if remaining > 0.5:
            audio_filters.append(f"atempo={remaining}")

        cmd = [
            self.ffmpeg,
            "-y",
            "-i", str(video),
            "-vf", video_filter,
        ]

        if audio_filters:
            cmd.extend(["-af", ",".join(audio_filters)])

        cmd.append(str(output))

        await self._run_ffmpeg(cmd)
        return output

    async def _run_ffmpeg(self, cmd: list[str]) -> None:
        """Run ffmpeg command."""
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            raise FFmpegError(f"FFmpeg failed: {stderr.decode()}")
