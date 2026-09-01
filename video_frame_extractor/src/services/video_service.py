"""Video processing service."""

from pathlib import Path
from typing import Dict

from ..core.models import CameraSet, ValidationResult, VideoInfo
from ..infrastructure.ffmpeg_wrapper import FFmpegWrapper


class VideoService:
    """Service for video analysis and frame extraction."""

    def __init__(self, ffmpeg: FFmpegWrapper):
        """Initialize video service.

        Args:
            ffmpeg: FFmpegWrapper instance for video operations
        """
        self.ffmpeg = ffmpeg

    def analyze_cameras(self, cameras: CameraSet) -> Dict[str, VideoInfo]:
        """Analyze all camera videos and extract metadata.

        Args:
            cameras: CameraSet containing paths to all camera videos

        Returns:
            Dictionary mapping camera names to VideoInfo objects

        Raises:
            FFmpegNotFoundError: If FFmpeg/FFprobe is not found
            VideoCorruptedError: If any video file is corrupted or unreadable
        """
        video_infos = {}
        camera_dict = cameras.to_dict()

        for camera_name, video_path in camera_dict.items():
            video_info = self.ffmpeg.get_video_info(video_path)
            video_infos[camera_name] = video_info

        return video_infos

    def validate_frame_counts(self, video_infos: Dict[str, VideoInfo]) -> ValidationResult:
        """Validate that all videos have compatible frame counts.

        Args:
            video_infos: Dictionary mapping camera names to VideoInfo objects

        Returns:
            ValidationResult with validation status and any warnings/errors
        """
        if not video_infos:
            return ValidationResult(
                is_valid=False,
                min_frame_count=0,
                errors=["No video information provided"]
            )

        frame_counts = [info.frame_count for info in video_infos.values()]
        min_frames = min(frame_counts)
        max_frames = max(frame_counts)

        warnings = []
        errors = []
        is_valid = True

        # Check for frame count mismatches
        if min_frames != max_frames:
            difference = max_frames - min_frames

            # If difference is more than 10% of minimum, it's an error
            if difference > min_frames * 0.1:
                errors.append(
                    f"Significant frame count difference detected: "
                    f"min={min_frames}, max={max_frames}, difference={difference}"
                )
                is_valid = False
            else:
                # Small difference is just a warning
                warnings.append(
                    f"Frame count mismatch detected: "
                    f"min={min_frames}, max={max_frames}, difference={difference}"
                )

        return ValidationResult(
            is_valid=is_valid,
            min_frame_count=min_frames,
            warnings=warnings,
            errors=errors
        )

    def extract_all_frames(self, video_path: Path, output_dir: Path) -> int:
        """Extract all frames from a video file.

        Args:
            video_path: Path to the video file
            output_dir: Directory where frames should be saved

        Returns:
            Number of frames extracted

        Raises:
            FFmpegNotFoundError: If FFmpeg is not found
            VideoCorruptedError: If video processing fails
        """
        # Create output pattern: output_dir/frame_000001.jpg, frame_000002.jpg, etc.
        output_pattern = str(output_dir / "frame_%06d.jpg")

        # Extract frames using FFmpeg wrapper
        frame_count = self.ffmpeg.extract_frames(video_path, output_pattern)

        return frame_count
