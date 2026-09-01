"""Integration tests for end-to-end workflows."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.cli.commands import parse_arguments
from src.config.settings import Settings
from src.core.exceptions import FFmpegNotFoundError, VideoFrameExtractorException
from src.core.models import (
    CameraSet,
    EpisodeMetadata,
    OutputMode,
    ProcessingResult,
    ValidationResult,
    VideoInfo,
)
from src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from src.repositories.file_repository import FileRepository
from src.services.episode_service import EpisodeService
from src.services.image_service import ImageService
from src.services.orchestrator import Orchestrator
from src.services.output_strategy import OutputStrategyFactory
from src.services.video_service import VideoService


class TestEndToEndPipelineIntegration:
    """Integration tests for complete pipeline workflows."""

    @pytest.fixture
    def mock_ffmpeg(self):
        """Create mock FFmpeg wrapper."""
        ffmpeg = MagicMock(spec=FFmpegWrapper)

        # Mock get_video_info to return realistic video info
        def probe_side_effect(video_path):
            return VideoInfo(
                path=video_path,
                width=640,
                height=480,
                fps=30.0,
                frame_count=100,
                duration=3.33
            )

        ffmpeg.get_video_info.side_effect = probe_side_effect
        ffmpeg.extract_frames.return_value = 100

        return ffmpeg

    @pytest.fixture
    def temp_dirs(self):
        """Create temporary input and output directories."""
        with tempfile.TemporaryDirectory() as input_dir, \
             tempfile.TemporaryDirectory() as output_dir:
            yield Path(input_dir), Path(output_dir)

    @pytest.fixture
    def mock_episode_structure(self, temp_dirs):
        """Create mock episode directory structure."""
        input_dir, _ = temp_dirs

        # Create episode with session
        episode_dir = input_dir / "episode_000"
        session_dir = episode_dir / "session_20260901_120000"
        session_dir.mkdir(parents=True)

        # Create mock video files
        cameras = [
            "cam_high",
            "cam_high_right",
            "cam_left_wrist",
            "cam_right_wrist"
        ]

        for camera in cameras:
            video_file = session_dir / f"{camera}.mp4"
            video_file.touch()

        return input_dir, episode_dir, session_dir

    def test_full_pipeline_mode_b_success(self, mock_ffmpeg, mock_episode_structure, temp_dirs):
        """Test complete pipeline with mode B (shared directories)."""
        input_dir, episode_dir, session_dir = mock_episode_structure
        _, output_dir = temp_dirs

        # Setup services
        settings = Settings()
        file_repo = FileRepository(settings)
        episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))
        video_service = VideoService(mock_ffmpeg)
        image_service = ImageService(settings.TARGET_SIZE)
        output_strategy = OutputStrategyFactory.create("B", settings)

        # Create orchestrator
        orchestrator = Orchestrator(
            episode_service,
            video_service,
            image_service,
            file_repo,
            output_strategy
        )

        # Mock image service batch_resize
        with patch.object(image_service, 'batch_resize', return_value=100):
            # Process episodes
            results = orchestrator.process_episodes(input_dir, output_dir, "B")

        # Assertions
        assert len(results) == 1
        result = results[0]
        assert result.success is True
        assert result.episode_id == 0
        assert result.frames_extracted == 400  # 4 cameras * 100 frames
        assert len(result.errors) == 0

    def test_full_pipeline_mode_a_success(self, mock_ffmpeg, mock_episode_structure, temp_dirs):
        """Test complete pipeline with mode A (separate directories)."""
        input_dir, episode_dir, session_dir = mock_episode_structure
        _, output_dir = temp_dirs

        # Setup services
        settings = Settings()
        file_repo = FileRepository(settings)
        episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))
        video_service = VideoService(mock_ffmpeg)
        image_service = ImageService(settings.TARGET_SIZE)
        output_strategy = OutputStrategyFactory.create("A", settings)

        # Create orchestrator
        orchestrator = Orchestrator(
            episode_service,
            video_service,
            image_service,
            file_repo,
            output_strategy
        )

        # Mock image service batch_resize
        with patch.object(image_service, 'batch_resize', return_value=100):
            # Process episodes
            results = orchestrator.process_episodes(input_dir, output_dir, OutputMode.SEPARATE)

        # Assertions
        assert len(results) == 1
        result = results[0]
        assert result.success is True
        assert result.frames_extracted == 400

    def test_pipeline_with_frame_count_mismatch(self, mock_ffmpeg, mock_episode_structure, temp_dirs):
        """Test pipeline handles frame count mismatches between cameras."""
        input_dir, episode_dir, session_dir = mock_episode_structure
        _, output_dir = temp_dirs

        # Configure mock to return different frame counts
        def probe_with_mismatch(video_path):
            if "cam_high.mp4" in str(video_path):
                frame_count = 100
            elif "cam_high_right.mp4" in str(video_path):
                frame_count = 95  # Mismatch
            else:
                frame_count = 100

            return VideoInfo(
                path=video_path,
                width=640,
                height=480,
                fps=30.0,
                frame_count=frame_count,
                duration=frame_count / 30.0
            )

        mock_ffmpeg.get_video_info.side_effect = probe_with_mismatch
        mock_ffmpeg.extract_frames.return_value = 100

        # Setup services
        settings = Settings()
        file_repo = FileRepository(settings)
        episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))
        video_service = VideoService(mock_ffmpeg)
        image_service = ImageService(settings.TARGET_SIZE)
        output_strategy = OutputStrategyFactory.create("B", settings)

        orchestrator = Orchestrator(
            episode_service,
            video_service,
            image_service,
            file_repo,
            output_strategy
        )

        # Mock image service to return appropriate counts
        def batch_resize_mock(temp_path, output_paths, max_frames):
            return min(len(output_paths), max_frames)

        with patch.object(image_service, 'batch_resize', side_effect=batch_resize_mock):
            results = orchestrator.process_episodes(input_dir, output_dir, "B")

        # Should succeed but with warnings
        assert len(results) == 1
        result = results[0]
        assert result.success is True
        assert len(result.warnings) > 0
        assert any("frame count" in w.lower() for w in result.warnings)

    def test_pipeline_with_multiple_episodes(self, mock_ffmpeg, temp_dirs):
        """Test pipeline processes multiple episodes in correct order."""
        input_dir, output_dir = temp_dirs

        # Create multiple episodes with different timestamps
        episodes_data = [
            ("episode_000", "session_20260901_120000"),
            ("episode_001", "session_20260901_110000"),  # Earlier timestamp
            ("episode_002", "session_20260901_130000"),  # Later timestamp
        ]

        for episode_name, session_name in episodes_data:
            episode_dir = input_dir / episode_name
            session_dir = episode_dir / session_name
            session_dir.mkdir(parents=True)

            for camera in ["cam_high", "cam_high_right", "cam_left_wrist", "cam_right_wrist"]:
                (session_dir / f"{camera}.mp4").touch()

        # Setup services
        settings = Settings()
        file_repo = FileRepository(settings)
        episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))
        video_service = VideoService(mock_ffmpeg)
        image_service = ImageService(settings.TARGET_SIZE)
        output_strategy = OutputStrategyFactory.create("B", settings)

        orchestrator = Orchestrator(
            episode_service,
            video_service,
            image_service,
            file_repo,
            output_strategy
        )

        with patch.object(image_service, 'batch_resize', return_value=100):
            results = orchestrator.process_episodes(input_dir, output_dir, "B")

        # Should process all 3 episodes, sorted by timestamp
        assert len(results) == 3
        assert all(r.success for r in results)

        # Episode IDs should be reassigned 0, 1, 2 based on timestamp order
        assert results[0].episode_id == 0  # Was episode_001 (earliest)
        assert results[1].episode_id == 1  # Was episode_000 (middle)
        assert results[2].episode_id == 2  # Was episode_002 (latest)


class TestCLIIntegration:
    """Integration tests for CLI argument parsing and validation."""

    def test_cli_argument_parsing_minimal(self, tmp_path):
        """Test CLI parsing with minimal required arguments."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()
        output_dir.parent.mkdir(exist_ok=True)

        args = parse_arguments([
            "--input", str(input_dir),
            "--output", str(output_dir)
        ])

        assert args.input == input_dir
        assert args.output == output_dir
        assert args.mode == "B"  # Default
        assert args.workers == 4  # Default

    def test_cli_argument_parsing_full(self, tmp_path):
        """Test CLI parsing with all arguments specified."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()
        output_dir.parent.mkdir(exist_ok=True)

        args = parse_arguments([
            "--input", str(input_dir),
            "--output", str(output_dir),
            "--mode", "A",
            "--workers", "8"
        ])

        assert args.input == input_dir
        assert args.output == output_dir
        assert args.mode == "A"
        assert args.workers == 8

    def test_cli_rejects_nonexistent_input(self, tmp_path):
        """Test CLI rejects non-existent input directory."""
        nonexistent = tmp_path / "does_not_exist"
        output_dir = tmp_path / "output"

        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", str(nonexistent),
                "--output", str(output_dir)
            ])

    def test_cli_rejects_invalid_mode(self, tmp_path):
        """Test CLI rejects invalid mode."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()

        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", str(input_dir),
                "--output", str(output_dir),
                "--mode", "C"  # Invalid
            ])

    def test_cli_rejects_negative_workers(self, tmp_path):
        """Test CLI rejects negative worker count."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()

        with pytest.raises(SystemExit):
            parse_arguments([
                "--input", str(input_dir),
                "--output", str(output_dir),
                "--workers", "-1"
            ])


class TestDependencyWiringIntegration:
    """Integration tests for dependency injection and wiring."""

    def test_dependency_wiring_creates_all_services(self):
        """Test that dependency wiring creates all required services."""
        from src.__main__ import wire_dependencies

        orchestrator, settings = wire_dependencies("B")

        # Verify orchestrator has all dependencies
        assert orchestrator is not None
        assert orchestrator.episode_service is not None
        assert orchestrator.video_service is not None
        assert orchestrator.image_service is not None
        assert orchestrator.file_repository is not None
        assert orchestrator.output_strategy is not None

        # Verify settings loaded
        assert settings is not None
        assert settings.TARGET_SIZE == (224, 224)

    def test_dependency_wiring_mode_a(self):
        """Test dependency wiring with mode A."""
        from src.__main__ import wire_dependencies

        orchestrator, settings = wire_dependencies("A")

        assert orchestrator is not None
        assert orchestrator.output_strategy is not None
        # Verify it's a separate mode strategy
        from src.services.output_strategy import SeparateDirectoryStrategy
        assert isinstance(orchestrator.output_strategy, SeparateDirectoryStrategy)

    def test_dependency_wiring_mode_b(self):
        """Test dependency wiring with mode B."""
        from src.__main__ import wire_dependencies

        orchestrator, settings = wire_dependencies("B")

        assert orchestrator is not None
        assert orchestrator.output_strategy is not None
        # Verify it's a shared mode strategy
        from src.services.output_strategy import SharedDirectoryStrategy
        assert isinstance(orchestrator.output_strategy, SharedDirectoryStrategy)


class TestErrorHandlingIntegration:
    """Integration tests for error handling across the pipeline."""

    @pytest.fixture
    def mock_failing_ffmpeg(self):
        """Create mock FFmpeg that simulates failures."""
        ffmpeg = MagicMock(spec=FFmpegWrapper)
        ffmpeg.get_video_info.side_effect = FFmpegNotFoundError("FFmpeg probe failed")
        return ffmpeg

    def test_pipeline_handles_ffmpeg_failure_gracefully(self, mock_failing_ffmpeg, tmp_path):
        """Test pipeline handles FFmpeg failures without crashing."""
        # Create episode structure
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        episode_dir = input_dir / "episode_000"
        session_dir = episode_dir / "session_20260901_120000"
        session_dir.mkdir(parents=True)

        for camera in ["cam_high", "cam_high_right", "cam_left_wrist", "cam_right_wrist"]:
            (session_dir / f"{camera}.mp4").touch()

        # Setup services with failing FFmpeg
        settings = Settings()
        file_repo = FileRepository(settings)
        episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))
        video_service = VideoService(mock_failing_ffmpeg)
        image_service = ImageService(settings.TARGET_SIZE)
        output_strategy = OutputStrategyFactory.create("B", settings)

        orchestrator = Orchestrator(
            episode_service,
            video_service,
            image_service,
            file_repo,
            output_strategy
        )

        # Process should not crash
        results = orchestrator.process_episodes(input_dir, output_dir, "B")

        # Should return failed result
        assert len(results) == 1
        result = results[0]
        assert result.success is False
        assert len(result.errors) > 0

    def test_pipeline_handles_incomplete_episodes(self, tmp_path):
        """Test pipeline skips episodes with missing camera files."""
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"

        # Create episode with missing camera
        episode_dir = input_dir / "episode_000"
        session_dir = episode_dir / "session_20260901_120000"
        session_dir.mkdir(parents=True)

        # Only create 3 out of 4 cameras
        for camera in ["cam_high", "cam_high_right", "cam_left_wrist"]:
            (session_dir / f"{camera}.mp4").touch()

        # Setup services
        settings = Settings()
        file_repo = FileRepository(settings)
        episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))

        # Discover episodes - should filter out incomplete
        episodes = episode_service.discover_episodes(input_dir)

        assert len(episodes) == 0  # Incomplete episode filtered out


class TestOutputStrategyIntegration:
    """Integration tests for output strategy implementations."""

    def test_shared_output_strategy_generates_correct_paths(self, tmp_path):
        """Test shared output strategy generates paths in correct format."""
        settings = Settings()
        strategy = OutputStrategyFactory.create("B", settings)

        output_dir = tmp_path / "output"

        # Generate paths for different episodes and cameras
        path1 = strategy.get_output_path(0, "cam_high", 0, output_dir)
        path2 = strategy.get_output_path(0, "cam_high", 1, output_dir)
        path3 = strategy.get_output_path(1, "cam_high", 0, output_dir)
        path4 = strategy.get_output_path(0, "cam_high_right", 0, output_dir)

        # Verify format includes camera name to prevent collisions
        assert path1.name == "episode_000000_cam_high_frame_000000.png"
        assert path2.name == "episode_000000_cam_high_frame_000001.png"
        assert path3.name == "episode_000001_cam_high_frame_000000.png"
        assert path4.name == "episode_000000_cam_high_right_frame_000000.png"

        # In shared mode, all cameras write to same directory
        assert path1.parent == path4.parent

        # But different cameras produce different file names (no collision)
        assert path1.name != path4.name

    def test_separate_output_strategy_generates_correct_paths(self, tmp_path):
        """Test separate output strategy generates paths in correct format."""
        settings = Settings()
        strategy = OutputStrategyFactory.create("A", settings)

        output_dir = tmp_path / "output"

        # Generate paths
        path1 = strategy.get_output_path(0, "cam_high", 0, output_dir)
        path2 = strategy.get_output_path(1, "cam_high", 0, output_dir)
        path3 = strategy.get_output_path(0, "cam_high_right", 0, output_dir)

        # Verify format includes camera in path
        assert "cam_high" in str(path1.parent)
        assert "cam_high_right" in str(path3.parent)

        # Different cameras go to different directories
        assert path1.parent != path3.parent
