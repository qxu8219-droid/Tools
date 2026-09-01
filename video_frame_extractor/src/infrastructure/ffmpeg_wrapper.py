"""FFmpeg wrapper for video processing operations."""

import json
import re
import subprocess
from pathlib import Path
from typing import Optional

from ..core.exceptions import FFmpegNotFoundError, VideoCorruptedError
from ..core.models import VideoInfo


class FFmpegWrapper:
    """Wrapper for FFmpeg video processing operations."""

    def __init__(
        self,
        ffmpeg_path: str = "ffmpeg",
        ffprobe_path: str = "ffprobe"
    ):
        """Initialize FFmpeg wrapper.

        Args:
            ffmpeg_path: Path to ffmpeg executable (default: "ffmpeg")
            ffprobe_path: Path to ffprobe executable (default: "ffprobe")
        """
        self.ffmpeg_path = ffmpeg_path
        self.ffprobe_path = ffprobe_path

    def _verify_ffmpeg(self) -> None:
        """Verify that FFmpeg is available.

        Raises:
            FFmpegNotFoundError: If FFmpeg is not found in the system.
        """
        try:
            subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                check=True,
                timeout=5
            )
        except (FileNotFoundError, subprocess.SubprocessError) as e:
            raise FFmpegNotFoundError(
                f"FFmpeg not found at '{self.ffmpeg_path}'. "
                "Please ensure FFmpeg is installed and in PATH."
            ) from e

    def _verify_ffprobe(self) -> None:
        """Verify that FFprobe is available.

        Raises:
            FFmpegNotFoundError: If FFprobe is not found in the system.
        """
        try:
            subprocess.run(
                [self.ffprobe_path, "-version"],
                capture_output=True,
                check=True,
                timeout=5
            )
        except (FileNotFoundError, subprocess.SubprocessError) as e:
            raise FFmpegNotFoundError(
                f"FFprobe not found at '{self.ffprobe_path}'. "
                "Please ensure FFmpeg is installed and in PATH."
            ) from e

    def get_video_info(self, video_path: Path) -> VideoInfo:
        """Extract video metadata using ffprobe.

        Args:
            video_path: Path to video file

        Returns:
            VideoInfo object with video metadata

        Raises:
            FFmpegNotFoundError: If ffprobe is not found
            VideoCorruptedError: If video file is corrupted or unreadable
        """
        self._verify_ffprobe()

        try:
            result = subprocess.run(
                [
                    self.ffprobe_path,
                    "-v", "quiet",
                    "-print_format", "json",
                    "-show_format",
                    "-show_streams",
                    str(video_path)
                ],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                raise VideoCorruptedError(
                    f"Failed to read video file '{video_path}': {result.stderr}"
                )

            data = json.loads(result.stdout)

            # Find video stream
            video_stream = None
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_stream = stream
                    break

            if not video_stream:
                raise VideoCorruptedError(
                    f"No video stream found in '{video_path}'"
                )

            # Extract basic info
            width = video_stream.get("width")
            height = video_stream.get("height")

            # Parse FPS (can be fraction like "30/1" or "30000/1001")
            fps_str = video_stream.get("r_frame_rate", "0/1")
            if "/" in fps_str:
                num, denom = fps_str.split("/")
                fps = float(num) / float(denom)
            else:
                fps = float(fps_str)

            # Get frame count
            frame_count = video_stream.get("nb_frames")
            if frame_count:
                frame_count = int(frame_count)

            # Get duration
            duration = data.get("format", {}).get("duration")
            if duration:
                duration = float(duration)

            # Calculate frame count from duration if not provided
            if frame_count is None and duration is not None and fps > 0:
                frame_count = int(duration * fps)

            if not all([width, height, fps, frame_count]):
                raise VideoCorruptedError(
                    f"Missing required video metadata in '{video_path}'"
                )

            return VideoInfo(
                path=video_path,
                width=width,
                height=height,
                fps=fps,
                frame_count=frame_count,
                duration=duration
            )

        except json.JSONDecodeError as e:
            raise VideoCorruptedError(
                f"Failed to parse ffprobe output for '{video_path}'"
            ) from e
        except (subprocess.TimeoutExpired, subprocess.SubprocessError) as e:
            raise VideoCorruptedError(
                f"Error running ffprobe on '{video_path}': {str(e)}"
            ) from e

    def extract_frames(
        self,
        video_path: Path,
        output_pattern: str,
        quality: int = 2
    ) -> int:
        """Extract all frames from a video file.

        Args:
            video_path: Path to video file
            output_pattern: Output pattern for frames (e.g., "frame_%06d.jpg")
            quality: JPEG quality (1-31, lower is better, default: 2)

        Returns:
            Number of frames extracted

        Raises:
            FFmpegNotFoundError: If ffmpeg is not found
            VideoCorruptedError: If video processing fails
        """
        self._verify_ffmpeg()

        try:
            result = subprocess.run(
                [
                    self.ffmpeg_path,
                    "-i", str(video_path),
                    "-q:v", str(quality),
                    output_pattern
                ],
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode != 0:
                raise VideoCorruptedError(
                    f"Failed to extract frames from '{video_path}': {result.stderr}"
                )

            # Parse frame count from stderr
            # FFmpeg outputs progress like: "frame=  150 fps=30 ..."
            frame_count = 0
            for line in result.stderr.split("\n"):
                match = re.search(r"frame=\s*(\d+)", line)
                if match:
                    frame_count = int(match.group(1))

            return frame_count

        except (subprocess.TimeoutExpired, subprocess.SubprocessError) as e:
            raise VideoCorruptedError(
                f"Error extracting frames from '{video_path}': {str(e)}"
            ) from e
