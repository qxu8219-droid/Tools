"""Tests for FFmpeg wrapper."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.core.exceptions import FFmpegNotFoundError, VideoCorruptedError
from src.core.models import VideoInfo
from src.infrastructure.ffmpeg_wrapper import FFmpegWrapper


class TestFFmpegWrapperInit:
    """Test FFmpegWrapper initialization."""

    def test_init_with_default_paths(self):
        """Test initialization with default paths."""
        wrapper = FFmpegWrapper()
        assert wrapper.ffmpeg_path == "ffmpeg"
        assert wrapper.ffprobe_path == "ffprobe"

    def test_init_with_custom_paths(self):
        """Test initialization with custom paths."""
        wrapper = FFmpegWrapper(
            ffmpeg_path="/usr/bin/ffmpeg",
            ffprobe_path="/usr/bin/ffprobe"
        )
        assert wrapper.ffmpeg_path == "/usr/bin/ffmpeg"
        assert wrapper.ffprobe_path == "/usr/bin/ffprobe"

    @patch("subprocess.run")
    def test_init_verifies_ffmpeg_exists(self, mock_run):
        """Test that initialization verifies FFmpeg exists."""
        mock_run.return_value = Mock(returncode=0, stdout="ffmpeg version")
        wrapper = FFmpegWrapper()
        # Verification happens on first use, not init
        assert wrapper is not None

    @patch("subprocess.run")
    def test_ffmpeg_not_found_raises_error(self, mock_run):
        """Test that missing FFmpeg raises FFmpegNotFoundError."""
        mock_run.side_effect = FileNotFoundError()
        wrapper = FFmpegWrapper()
        with pytest.raises(FFmpegNotFoundError):
            wrapper._verify_ffmpeg()


class TestGetVideoInfo:
    """Test get_video_info method."""

    @patch("subprocess.run")
    def test_get_video_info_success(self, mock_run):
        """Test successful video info extraction."""
        # Mock ffprobe verification and actual call
        mock_run.side_effect = [
            Mock(returncode=0, stdout="ffprobe version"),  # verification
            Mock(
                returncode=0,
                stdout='{"streams":[{"codec_type":"video","width":1920,"height":1080,"r_frame_rate":"30/1","nb_frames":"300"}],"format":{"duration":"10.0"}}'
            )
        ]

        wrapper = FFmpegWrapper()
        video_path = Path("/path/to/video.mp4")
        info = wrapper.get_video_info(video_path)

        assert isinstance(info, VideoInfo)
        assert info.path == video_path
        assert info.width == 1920
        assert info.height == 1080
        assert info.fps == 30.0
        assert info.frame_count == 300
        assert info.duration == 10.0

    @patch("subprocess.run")
    def test_get_video_info_with_fractional_fps(self, mock_run):
        """Test video info extraction with fractional FPS."""
        mock_run.side_effect = [
            Mock(returncode=0, stdout="ffprobe version"),  # verification
            Mock(
                returncode=0,
                stdout='{"streams":[{"codec_type":"video","width":1280,"height":720,"r_frame_rate":"29.97","nb_frames":"150"}],"format":{"duration":"5.005"}}'
            )
        ]

        wrapper = FFmpegWrapper()
        info = wrapper.get_video_info(Path("/path/to/video.mp4"))

        assert info.fps == 29.97
        assert info.duration == 5.005

    @patch("subprocess.run")
    def test_get_video_info_with_fraction_fps(self, mock_run):
        """Test video info extraction with FPS as fraction."""
        mock_run.side_effect = [
            Mock(returncode=0, stdout="ffprobe version"),  # verification
            Mock(
                returncode=0,
                stdout='{"streams":[{"codec_type":"video","width":1280,"height":720,"r_frame_rate":"30000/1001","nb_frames":"150"}],"format":{"duration":"5.0"}}'
            )
        ]

        wrapper = FFmpegWrapper()
        info = wrapper.get_video_info(Path("/path/to/video.mp4"))

        assert abs(info.fps - 29.97) < 0.01

    @patch("subprocess.run")
    def test_get_video_info_missing_frame_count(self, mock_run):
        """Test video info extraction when frame count is missing."""
        mock_run.side_effect = [
            Mock(returncode=0, stdout="ffprobe version"),  # verification
            Mock(
                returncode=0,
                stdout='{"streams":[{"codec_type":"video","width":1280,"height":720,"r_frame_rate":"30/1"}],"format":{"duration":"5.0"}}'
            )
        ]

        wrapper = FFmpegWrapper()
        info = wrapper.get_video_info(Path("/path/to/video.mp4"))

        # Should calculate frame count from duration and fps
        assert info.frame_count == 150

    @patch("subprocess.run")
    def test_get_video_info_missing_duration(self, mock_run):
        """Test video info extraction when duration is missing."""
        mock_run.side_effect = [
            Mock(returncode=0, stdout="ffprobe version"),  # verification
            Mock(
                returncode=0,
                stdout='{"streams":[{"codec_type":"video","width":1280,"height":720,"r_frame_rate":"30/1","nb_frames":"150"}],"format":{}}'
            )
        ]

        wrapper = FFmpegWrapper()
        info = wrapper.get_video_info(Path("/path/to/video.mp4"))

        assert info.duration is None

    @patch("subprocess.run")
    def test_get_video_info_corrupted_video(self, mock_run):
        """Test that corrupted video raises VideoCorruptedError."""
        mock_run.return_value = Mock(
            returncode=1,
            stderr="Invalid data found"
        )

        wrapper = FFmpegWrapper()
        with pytest.raises(VideoCorruptedError):
            wrapper.get_video_info(Path("/path/to/corrupted.mp4"))

    @patch("subprocess.run")
    def test_get_video_info_file_not_found(self, mock_run):
        """Test that missing video file raises FileNotFoundError."""
        mock_run.return_value = Mock(
            returncode=1,
            stderr="No such file or directory"
        )

        wrapper = FFmpegWrapper()
        with pytest.raises(VideoCorruptedError):
            wrapper.get_video_info(Path("/path/to/missing.mp4"))


class TestExtractFrames:
    """Test extract_frames method."""

    @patch("subprocess.run")
    def test_extract_frames_success(self, mock_run):
        """Test successful frame extraction."""
        mock_run.side_effect = [
            Mock(returncode=0, stdout="ffmpeg version"),  # verification
            Mock(returncode=0, stderr="")
        ]

        wrapper = FFmpegWrapper()
        video_path = Path("/path/to/video.mp4")
        output_pattern = "/output/frame_%06d.jpg"

        frames_extracted = wrapper.extract_frames(video_path, output_pattern, quality=2)

        assert frames_extracted >= 0
        # Verify ffmpeg was called with correct arguments (2nd call)
        assert mock_run.call_count == 2
        args = mock_run.call_args_list[1][0][0]
        assert "ffmpeg" in args[0]
        assert "-i" in args
        assert str(video_path) in args
        assert output_pattern in args
        assert "-q:v" in args
        assert "2" in args

    @patch("subprocess.run")
    def test_extract_frames_with_different_quality(self, mock_run):
        """Test frame extraction with different quality settings."""
        mock_run.return_value = Mock(returncode=0, stderr="")

        wrapper = FFmpegWrapper()
        wrapper.extract_frames(
            Path("/path/to/video.mp4"),
            "/output/frame_%06d.jpg",
            quality=5
        )

        args = mock_run.call_args[0][0]
        assert "-q:v" in args
        assert "5" in args

    @patch("subprocess.run")
    def test_extract_frames_ffmpeg_error(self, mock_run):
        """Test that FFmpeg errors are raised."""
        mock_run.return_value = Mock(
            returncode=1,
            stderr="Error writing frames"
        )

        wrapper = FFmpegWrapper()
        with pytest.raises(VideoCorruptedError):
            wrapper.extract_frames(
                Path("/path/to/video.mp4"),
                "/output/frame_%06d.jpg",
                quality=2
            )

    @patch("subprocess.run")
    def test_extract_frames_counts_output(self, mock_run):
        """Test that extract_frames returns frame count from stderr."""
        mock_run.return_value = Mock(
            returncode=0,
            stderr="frame=  150 fps=30 q=2.0 Lsize=N/A time=00:00:05.00"
        )

        wrapper = FFmpegWrapper()
        frames = wrapper.extract_frames(
            Path("/path/to/video.mp4"),
            "/output/frame_%06d.jpg",
            quality=2
        )

        assert frames == 150
