"""Custom exceptions for video frame extractor."""


class FFmpegNotFoundError(Exception):
    """Raised when FFmpeg is not found in the system."""
    pass


class VideoCorruptedError(Exception):
    """Raised when a video file is corrupted or unreadable."""
    pass


class InsufficientDiskSpaceError(Exception):
    """Raised when there is insufficient disk space for extraction."""
    pass


class InvalidConfigurationError(Exception):
    """Raised when configuration is invalid or missing required fields."""
    pass
