"""Tests for video_service module."""

from pathlib import Path
from unittest.mock import Mock, patch, call

import pytest

from src.core.models import VideoInfo, ValidationResult, CameraSet
from src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from src.services.video_service import VideoService


@pytest.fixture
def mock_ffmpeg():
    """Create a mock FFmpegWrapper."""
    return Mock(spec=FFmpegWrapper)


@pytest.fixture
def video_service(mock_ffmpeg):
    """Create a VideoService instance with mock FFmpeg."""
    return VideoService(mock_ffmpeg)


@pytest.fixture
def sample_camera_set():
    """Create a sample CameraSet."""
    return CameraSet(
        cam_high=Path("/data/cam_high.mp4"),
        cam_high_right=Path("/data/cam_high_right.mp4"),
        cam_left_wrist=Path("/data/cam_left_wrist.mp4"),
        cam_right_wrist=Path("/data/cam_right_wrist.mp4")
    )


@pytest.fixture
def sample_video_infos():
    """Create sample video infos."""
    return {
        "cam_high": VideoInfo(
            path=Path("/data/cam_high.mp4"),
            width=1920,
            height=1080,
            fps=30.0,
            frame_count=300,
            duration=10.0
        ),
        "cam_high_right": VideoInfo(
            path=Path("/data/cam_high_right.mp4"),
            width=1920,
            height=1080,
            fps=30.0,
            frame_count=300,
            duration=10.0
        ),
        "cam_left_wrist": VideoInfo(
            path=Path("/data/cam_left_wrist.mp4"),
            width=640,
            height=480,
            fps=30.0,
            frame_count=300,
            duration=10.0
        ),
        "cam_right_wrist": VideoInfo(
            path=Path("/data/cam_right_wrist.mp4"),
            width=640,
            height=480,
            fps=30.0,
            frame_count=300,
            duration=10.0
        )
    }


class TestVideoServiceInit:
    """Tests for VideoService initialization."""

    def test_init_with_ffmpeg_wrapper(self, mock_ffmpeg):
        """Test initialization with FFmpegWrapper."""
        service = VideoService(mock_ffmpeg)
        assert service.ffmpeg == mock_ffmpeg


class TestAnalyzeCameras:
    """Tests for analyze_cameras method."""

    def test_analyze_cameras_success(self, video_service, mock_ffmpeg, sample_camera_set):
        """Test analyzing cameras successfully."""
        # Setup mock return values
        video_infos = [
            VideoInfo(Path("/data/cam_high.mp4"), 1920, 1080, 30.0, 300, 10.0),
            VideoInfo(Path("/data/cam_high_right.mp4"), 1920, 1080, 30.0, 300, 10.0),
            VideoInfo(Path("/data/cam_left_wrist.mp4"), 640, 480, 30.0, 300, 10.0),
            VideoInfo(Path("/data/cam_right_wrist.mp4"), 640, 480, 30.0, 300, 10.0)
        ]
        mock_ffmpeg.get_video_info.side_effect = video_infos

        result = video_service.analyze_cameras(sample_camera_set)

        # Verify result
        assert len(result) == 4
        assert "cam_high" in result
        assert "cam_high_right" in result
        assert "cam_left_wrist" in result
        assert "cam_right_wrist" in result

        assert result["cam_high"].width == 1920
        assert result["cam_high"].frame_count == 300

        # Verify ffmpeg was called for each camera
        assert mock_ffmpeg.get_video_info.call_count == 4

    def test_analyze_cameras_calls_ffmpeg_for_each_camera(
        self, video_service, mock_ffmpeg, sample_camera_set
    ):
        """Test that analyze_cameras calls FFmpeg for each camera."""
        mock_ffmpeg.get_video_info.return_value = VideoInfo(
            Path("/data/test.mp4"), 1920, 1080, 30.0, 300, 10.0
        )

        video_service.analyze_cameras(sample_camera_set)

        # Check that get_video_info was called with each camera path
        expected_calls = [
            call(Path("/data/cam_high.mp4")),
            call(Path("/data/cam_high_right.mp4")),
            call(Path("/data/cam_left_wrist.mp4")),
            call(Path("/data/cam_right_wrist.mp4"))
        ]
        mock_ffmpeg.get_video_info.assert_has_calls(expected_calls, any_order=True)


class TestValidateFrameCounts:
    """Tests for validate_frame_counts method."""

    def test_validate_frame_counts_all_equal(self, video_service, sample_video_infos):
        """Test validation when all frame counts are equal."""
        result = video_service.validate_frame_counts(sample_video_infos)

        assert result.is_valid is True
        assert result.min_frame_count == 300
        assert len(result.warnings) == 0
        assert len(result.errors) == 0

    def test_validate_frame_counts_with_differences(self, video_service):
        """Test validation when frame counts differ."""
        video_infos = {
            "cam_high": VideoInfo(Path("/data/cam_high.mp4"), 1920, 1080, 30.0, 300, 10.0),
            "cam_high_right": VideoInfo(Path("/data/cam_high_right.mp4"), 1920, 1080, 30.0, 295, 10.0),
            "cam_left_wrist": VideoInfo(Path("/data/cam_left_wrist.mp4"), 640, 480, 30.0, 298, 10.0),
            "cam_right_wrist": VideoInfo(Path("/data/cam_right_wrist.mp4"), 640, 480, 30.0, 300, 10.0)
        }

        result = video_service.validate_frame_counts(video_infos)

        assert result.is_valid is True
        assert result.min_frame_count == 295
        assert len(result.warnings) == 1
        assert "frame count mismatch" in result.warnings[0].lower()

    def test_validate_frame_counts_large_difference(self, video_service):
        """Test validation when frame counts have large differences."""
        video_infos = {
            "cam_high": VideoInfo(Path("/data/cam_high.mp4"), 1920, 1080, 30.0, 300, 10.0),
            "cam_high_right": VideoInfo(Path("/data/cam_high_right.mp4"), 1920, 1080, 30.0, 250, 10.0),
            "cam_left_wrist": VideoInfo(Path("/data/cam_left_wrist.mp4"), 640, 480, 30.0, 299, 10.0),
            "cam_right_wrist": VideoInfo(Path("/data/cam_right_wrist.mp4"), 640, 480, 30.0, 300, 10.0)
        }

        result = video_service.validate_frame_counts(video_infos)

        assert result.is_valid is False
        assert result.min_frame_count == 250
        assert len(result.errors) == 1
        assert "significant frame count difference" in result.errors[0].lower()

    def test_validate_frame_counts_empty_dict(self, video_service):
        """Test validation with empty video infos."""
        result = video_service.validate_frame_counts({})

        assert result.is_valid is False
        assert result.min_frame_count == 0
        assert len(result.errors) == 1


class TestExtractAllFrames:
    """Tests for extract_all_frames method."""

    def test_extract_all_frames_success(self, video_service, mock_ffmpeg):
        """Test extracting all frames successfully."""
        video_path = Path("/data/video.mp4")
        output_dir = Path("/output")
        mock_ffmpeg.extract_frames.return_value = 300

        result = video_service.extract_all_frames(video_path, output_dir)

        assert result == 300
        mock_ffmpeg.extract_frames.assert_called_once()

        # Verify the output pattern includes the output directory
        call_args = mock_ffmpeg.extract_frames.call_args
        assert call_args[0][0] == video_path
        assert str(output_dir) in call_args[0][1]

    def test_extract_all_frames_uses_correct_pattern(self, video_service, mock_ffmpeg):
        """Test that extract_all_frames uses correct output pattern."""
        video_path = Path("/data/video.mp4")
        output_dir = Path("/output")
        mock_ffmpeg.extract_frames.return_value = 150

        video_service.extract_all_frames(video_path, output_dir)

        call_args = mock_ffmpeg.extract_frames.call_args
        output_pattern = call_args[0][1]

        # Pattern should include the directory and use 6-digit frame numbering
        assert "frame_" in output_pattern
        assert "%06d" in output_pattern
        assert ".jpg" in output_pattern

    def test_extract_all_frames_zero_frames(self, video_service, mock_ffmpeg):
        """Test extracting frames returns zero if no frames extracted."""
        video_path = Path("/data/video.mp4")
        output_dir = Path("/output")
        mock_ffmpeg.extract_frames.return_value = 0

        result = video_service.extract_all_frames(video_path, output_dir)

        assert result == 0
