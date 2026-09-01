"""Core data models for video frame extractor."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class OutputMode(Enum):
    """Output mode for frame extraction."""
    SEPARATE = "A"
    SHARED = "B"


@dataclass
class VideoInfo:
    """Information about a video file."""
    path: str
    width: int
    height: int
    fps: float
    frame_count: int
    duration: float


@dataclass
class CameraSet:
    """Set of camera video paths for an episode."""
    cam_high: Optional[str] = None
    cam_high_right: Optional[str] = None
    cam_left_wrist: Optional[str] = None
    cam_right_wrist: Optional[str] = None

    def to_dict(self) -> Dict[str, Optional[str]]:
        """Convert camera set to dictionary."""
        return {
            "cam_high": self.cam_high,
            "cam_high_right": self.cam_high_right,
            "cam_left_wrist": self.cam_left_wrist,
            "cam_right_wrist": self.cam_right_wrist,
        }

    def is_complete(self) -> bool:
        """Check if all cameras are present."""
        return all([
            self.cam_high is not None,
            self.cam_high_right is not None,
            self.cam_left_wrist is not None,
            self.cam_right_wrist is not None,
        ])


@dataclass
class EpisodeMetadata:
    """Metadata for an episode."""
    episode_id: str
    original_path: str
    session_timestamp: datetime
    cameras: CameraSet
    video_infos: Dict[str, VideoInfo]


@dataclass
class ValidationResult:
    """Result of video validation."""
    is_valid: bool
    min_frame_count: int
    warnings: List[str]
    errors: List[str]


@dataclass
class ProcessingResult:
    """Result of frame extraction processing."""
    episode_id: str
    success: bool
    frames_extracted: int
    warnings: List[str]
    errors: List[str]
    processing_time: float
