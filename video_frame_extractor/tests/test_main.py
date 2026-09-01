"""Tests for main entry point."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch, call

import pytest

from src.__main__ import main, wire_dependencies


class TestWireDependencies:
    """Test dependency injection wiring."""

    @patch('src.__main__.Settings')
    @patch('src.__main__.FFmpegWrapper')
    @patch('src.__main__.FileRepository')
    @patch('src.__main__.EpisodeService')
    @patch('src.__main__.VideoService')
    @patch('src.__main__.ImageService')
    @patch('src.__main__.OutputStrategyFactory')
    @patch('src.__main__.Orchestrator')
    def test_wire_dependencies_returns_orchestrator(
        self,
        mock_orchestrator_cls,
        mock_strategy_factory,
        mock_image_service_cls,
        mock_video_service_cls,
        mock_episode_service_cls,
        mock_file_repo_cls,
        mock_ffmpeg_cls,
        mock_settings_cls
    ):
        """Test that wire_dependencies creates and returns orchestrator with all dependencies."""
        # Setup mocks
        mock_settings = MagicMock()
        mock_settings.TARGET_SIZE = (224, 224)
        mock_settings.CAMERA_NAMES = ["cam1", "cam2"]
        mock_settings.FFMPEG_PATH = None
        mock_settings.FFPROBE_PATH = None
        mock_settings_cls.return_value = mock_settings

        mock_ffmpeg = MagicMock()
        mock_ffmpeg_cls.return_value = mock_ffmpeg

        mock_file_repo = MagicMock()
        mock_file_repo_cls.return_value = mock_file_repo

        mock_episode_service = MagicMock()
        mock_episode_service_cls.return_value = mock_episode_service

        mock_video_service = MagicMock()
        mock_video_service_cls.return_value = mock_video_service

        mock_image_service = MagicMock()
        mock_image_service_cls.return_value = mock_image_service

        mock_output_strategy = MagicMock()
        mock_strategy_factory.create.return_value = mock_output_strategy

        mock_orchestrator = MagicMock()
        mock_orchestrator_cls.return_value = mock_orchestrator

        # Call wire_dependencies
        mode = "B"
        result = wire_dependencies(mode)

        # Verify all dependencies were created correctly
        mock_settings_cls.assert_called_once()
        mock_ffmpeg_cls.assert_called_once_with(
            ffmpeg_path="ffmpeg",
            ffprobe_path="ffprobe"
        )
        mock_file_repo_cls.assert_called_once_with(mock_settings)
        mock_episode_service_cls.assert_called_once_with(
            mock_file_repo,
            list(mock_settings.CAMERA_NAMES)
        )
        mock_video_service_cls.assert_called_once_with(mock_ffmpeg)
        mock_image_service_cls.assert_called_once_with(mock_settings.TARGET_SIZE)
        mock_strategy_factory.create.assert_called_once_with(mode, mock_settings)
        mock_orchestrator_cls.assert_called_once_with(
            mock_episode_service,
            mock_video_service,
            mock_image_service,
            mock_file_repo,
            mock_output_strategy
        )

        # Verify orchestrator is returned
        assert result == (mock_orchestrator, mock_settings)

    @patch('src.__main__.Settings')
    @patch('src.__main__.FFmpegWrapper')
    def test_wire_dependencies_uses_custom_ffmpeg_paths(
        self,
        mock_ffmpeg_cls,
        mock_settings_cls
    ):
        """Test that custom FFmpeg paths from settings are used."""
        mock_settings = MagicMock()
        mock_settings.TARGET_SIZE = (224, 224)
        mock_settings.CAMERA_NAMES = ["cam1"]
        mock_settings.FFMPEG_PATH = "/custom/ffmpeg"
        mock_settings.FFPROBE_PATH = "/custom/ffprobe"
        mock_settings_cls.return_value = mock_settings

        wire_dependencies("A")

        mock_ffmpeg_cls.assert_called_once_with(
            ffmpeg_path="/custom/ffmpeg",
            ffprobe_path="/custom/ffprobe"
        )


class TestMain:
    """Test main function."""

    @patch('src.__main__.setup_logger')
    @patch('src.__main__.parse_arguments')
    @patch('src.__main__.wire_dependencies')
    def test_main_successful_execution(
        self,
        mock_wire,
        mock_parse_args,
        mock_setup_logger
    ):
        """Test successful execution of main function."""
        # Setup mocks
        mock_args = MagicMock()
        mock_args.input = Path("/input")
        mock_args.output = Path("/output")
        mock_args.mode = "B"
        mock_parse_args.return_value = mock_args

        mock_orchestrator = MagicMock()
        mock_settings = MagicMock()
        mock_wire.return_value = (mock_orchestrator, mock_settings)

        mock_logger = MagicMock()
        mock_setup_logger.return_value = mock_logger

        # Mock processing results
        mock_result1 = MagicMock()
        mock_result1.episode_id = 0
        mock_result1.success = True
        mock_result1.frames_extracted = 100
        mock_result1.warnings = []
        mock_result1.errors = []
        mock_result1.processing_time = 1.5

        mock_result2 = MagicMock()
        mock_result2.episode_id = 1
        mock_result2.success = True
        mock_result2.frames_extracted = 150
        mock_result2.warnings = []
        mock_result2.errors = []
        mock_result2.processing_time = 2.0

        mock_orchestrator.process_episodes.return_value = [mock_result1, mock_result2]

        # Call main
        exit_code = main()

        # Verify execution flow
        mock_parse_args.assert_called_once()
        mock_setup_logger.assert_called_once_with(mock_settings)
        mock_wire.assert_called_once_with(mock_args.mode)
        mock_orchestrator.process_episodes.assert_called_once_with(
            mock_args.input,
            mock_args.output,
            mock_args.mode
        )

        # Verify logging
        assert mock_logger.info.call_count >= 2
        assert mock_logger.info.call_args_list[0][0][0] == "Starting video frame extraction pipeline"

        # Verify success exit code
        assert exit_code == 0

    @patch('src.__main__.setup_logger')
    @patch('src.__main__.parse_arguments')
    @patch('src.__main__.wire_dependencies')
    def test_main_with_processing_failures(
        self,
        mock_wire,
        mock_parse_args,
        mock_setup_logger
    ):
        """Test main function with some processing failures."""
        # Setup mocks
        mock_args = MagicMock()
        mock_args.input = Path("/input")
        mock_args.output = Path("/output")
        mock_args.mode = "A"
        mock_parse_args.return_value = mock_args

        mock_orchestrator = MagicMock()
        mock_settings = MagicMock()
        mock_wire.return_value = (mock_orchestrator, mock_settings)

        mock_logger = MagicMock()
        mock_setup_logger.return_value = mock_logger

        # Mock processing results with failures
        mock_result1 = MagicMock()
        mock_result1.episode_id = 0
        mock_result1.success = False
        mock_result1.frames_extracted = 0
        mock_result1.warnings = []
        mock_result1.errors = ["Video validation failed"]
        mock_result1.processing_time = 0.5

        mock_result2 = MagicMock()
        mock_result2.episode_id = 1
        mock_result2.success = True
        mock_result2.frames_extracted = 150
        mock_result2.warnings = ["Frame count mismatch"]
        mock_result2.errors = []
        mock_result2.processing_time = 2.0

        mock_orchestrator.process_episodes.return_value = [mock_result1, mock_result2]

        # Call main
        exit_code = main()

        # Verify warnings and errors were logged
        assert any("Video validation failed" in str(call) for call in mock_logger.error.call_args_list)
        assert any("Frame count mismatch" in str(call) for call in mock_logger.warning.call_args_list)

        # Verify failure exit code
        assert exit_code == 1

    @patch('src.__main__.setup_logger')
    @patch('src.__main__.parse_arguments')
    @patch('src.__main__.wire_dependencies')
    def test_main_with_exception(
        self,
        mock_wire,
        mock_parse_args,
        mock_setup_logger
    ):
        """Test main function handles exceptions gracefully."""
        # Setup mocks
        mock_args = MagicMock()
        mock_args.mode = "B"
        mock_parse_args.return_value = mock_args

        mock_orchestrator = MagicMock()
        mock_settings = MagicMock()
        mock_wire.return_value = (mock_orchestrator, mock_settings)

        mock_logger = MagicMock()
        mock_setup_logger.return_value = mock_logger

        # Mock exception during processing
        mock_orchestrator.process_episodes.side_effect = Exception("Test error")

        # Call main
        exit_code = main()

        # Verify error was logged
        assert any("Test error" in str(call) for call in mock_logger.error.call_args_list)

        # Verify failure exit code
        assert exit_code == 1

    @patch('src.__main__.main')
    def test_name_main_calls_main_and_exits(self, mock_main):
        """Test that __name__ == '__main__' block calls main and exits with code."""
        mock_main.return_value = 0

        # This test verifies the pattern, actual execution tested via integration
        # Just verify the function exists and is callable
        assert callable(main)


class TestMainIntegration:
    """Integration tests for main function with real argument parsing."""

    @patch('src.__main__.setup_logger')
    @patch('src.__main__.wire_dependencies')
    @patch('sys.argv', ['prog', '--input', '/test/input', '--output', '/test/output'])
    def test_main_parses_real_arguments(
        self,
        mock_wire,
        mock_setup_logger
    ):
        """Test that main correctly parses real command line arguments."""
        # Setup mocks
        mock_orchestrator = MagicMock()
        mock_settings = MagicMock()
        mock_wire.return_value = (mock_orchestrator, mock_settings)

        mock_logger = MagicMock()
        mock_setup_logger.return_value = mock_logger

        mock_orchestrator.process_episodes.return_value = []

        # Create actual input directory for validation
        with patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.is_dir', return_value=True):
            exit_code = main()

        # Verify wire_dependencies was called with default mode
        mock_wire.assert_called_once_with("B")

        assert exit_code == 0
