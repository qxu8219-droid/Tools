"""Custom exceptions for video frame extractor."""


class VideoFrameExtractorException(Exception):
    """Base exception for all video frame extractor errors."""
    pass


class FFmpegNotFoundError(VideoFrameExtractorException):
    """Raised when FFmpeg is not found in the system."""
    pass


class VideoCorruptedError(VideoFrameExtractorException):
    """Raised when a video file is corrupted or unreadable."""
    pass


class InsufficientDiskSpaceError(VideoFrameExtractorException):
    """Raised when there is insufficient disk space for extraction."""
    pass


class InvalidConfigurationError(VideoFrameExtractorException):
    """Raised when configuration is invalid or missing required fields."""
    pass
