"""Core data models for video frame extractor."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional


class OutputMode(str, Enum):
    """Output mode for frame extraction."""
    SEPARATE = "A"
    SHARED = "B"


@dataclass
class VideoInfo:
    """Information about a video file."""
    path: Path
    width: int
    height: int
    fps: float
    frame_count: int
    duration: Optional[float]


@dataclass
class CameraSet:
    """Set of camera video paths for an episode."""
    cam_high: Path
    cam_high_right: Path
    cam_left_wrist: Path
    cam_right_wrist: Path

    def to_dict(self) -> Dict[str, Path]:
        """Convert camera set to dictionary."""
        return {
            "cam_high": self.cam_high,
            "cam_high_right": self.cam_high_right,
            "cam_left_wrist": self.cam_left_wrist,
            "cam_right_wrist": self.cam_right_wrist,
        }

    def is_complete(self) -> bool:
        """Check if all camera files exist."""
        return all([
            self.cam_high.exists(),
            self.cam_high_right.exists(),
            self.cam_left_wrist.exists(),
            self.cam_right_wrist.exists(),
        ])


@dataclass
class EpisodeMetadata:
    """Metadata for an episode."""
    episode_id: int
    original_path: Path
    session_timestamp: datetime
    cameras: CameraSet
    video_infos: Optional[Dict[str, VideoInfo]]


@dataclass
class ValidationResult:
    """Result of video validation."""
    is_valid: bool
    min_frame_count: int
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


@dataclass
class ProcessingResult:
    """Result of frame extraction processing."""
    episode_id: int
    success: bool
    frames_extracted: int
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    processing_time: float = 0.0
