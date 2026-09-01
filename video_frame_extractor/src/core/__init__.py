"""Core models and exceptions for video frame extractor."""

from .exceptions import (
    FFmpegNotFoundError,
    VideoCorruptedError,
    InsufficientDiskSpaceError,
    InvalidConfigurationError,
)
from .models import (
    OutputMode,
    VideoInfo,
    CameraSet,
    EpisodeMetadata,
    ValidationResult,
    ProcessingResult,
)

__all__ = [
    "FFmpegNotFoundError",
    "VideoCorruptedError",
    "InsufficientDiskSpaceError",
    "InvalidConfigurationError",
    "OutputMode",
    "VideoInfo",
    "CameraSet",
    "EpisodeMetadata",
    "ValidationResult",
    "ProcessingResult",
]
