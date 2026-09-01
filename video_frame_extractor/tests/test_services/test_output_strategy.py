"""Tests for output strategy pattern."""

import pytest
from pathlib import Path
from src.core.models import OutputMode
from src.config.settings import Settings
from src.services.output_strategy import (
    OutputStrategy,
    SeparateDirectoryStrategy,
    SharedDirectoryStrategy,
    OutputStrategyFactory
)


class TestSeparateDirectoryStrategy:
    """Tests for SEPARATE output mode strategy."""

    def test_get_output_path_separate_mode(self):
        """Test path generation for separate directory mode."""
        strategy = SeparateDirectoryStrategy()
        output_dir = Path("/data/outputs")

        result = strategy.get_output_path(
            episode_id=1,
            camera="cam_high",
            frame_id=100,
            output_dir=output_dir
        )

        expected = Path("/data/outputs/observation.images.cam_high/episode_000001_frame_000100.png")
        assert result == expected

    def test_get_output_path_different_camera(self):
        """Test path generation for different cameras in separate mode."""
        strategy = SeparateDirectoryStrategy()
        output_dir = Path("/data/outputs")

        result = strategy.get_output_path(
            episode_id=5,
            camera="cam_left_wrist",
            frame_id=999,
            output_dir=output_dir
        )

        expected = Path("/data/outputs/observation.images.cam_left_wrist/episode_000005_frame_000999.png")
        assert result == expected

    def test_get_output_path_large_numbers(self):
        """Test path generation with large episode and frame IDs."""
        strategy = SeparateDirectoryStrategy()
        output_dir = Path("/data/outputs")

        result = strategy.get_output_path(
            episode_id=999,
            camera="cam_right_wrist",
            frame_id=123456,
            output_dir=output_dir
        )

        expected = Path("/data/outputs/observation.images.cam_right_wrist/episode_000999_frame_123456.png")
        assert result == expected


class TestSharedDirectoryStrategy:
    """Tests for SHARED output mode strategy."""

    def test_get_output_path_shared_mode(self):
        """Test path generation for shared directory mode."""
        strategy = SharedDirectoryStrategy()
        output_dir = Path("/data/outputs")

        result = strategy.get_output_path(
            episode_id=1,
            camera="cam_high",
            frame_id=100,
            output_dir=output_dir
        )

        expected = Path("/data/outputs/episode_000001_cam_high_frame_000100.png")
        assert result == expected

    def test_get_output_path_different_cameras_different_paths(self):
        """Test that different cameras with same frame ID produce different paths."""
        strategy = SharedDirectoryStrategy()
        output_dir = Path("/data/outputs")

        result1 = strategy.get_output_path(
            episode_id=2,
            camera="cam_high",
            frame_id=50,
            output_dir=output_dir
        )

        result2 = strategy.get_output_path(
            episode_id=2,
            camera="cam_left_wrist",
            frame_id=50,
            output_dir=output_dir
        )

        # In shared mode, camera name is included to prevent file collisions
        assert result1 != result2
        assert result1 == Path("/data/outputs/episode_000002_cam_high_frame_000050.png")
        assert result2 == Path("/data/outputs/episode_000002_cam_left_wrist_frame_000050.png")

    def test_get_output_path_large_numbers(self):
        """Test path generation with large episode and frame IDs."""
        strategy = SharedDirectoryStrategy()
        output_dir = Path("/data/outputs")

        result = strategy.get_output_path(
            episode_id=999,
            camera="cam_high_right",
            frame_id=123456,
            output_dir=output_dir
        )

        expected = Path("/data/outputs/episode_000999_cam_high_right_frame_123456.png")
        assert result == expected


class TestOutputStrategyFactory:
    """Tests for OutputStrategyFactory."""

    def test_create_separate_strategy_from_outputmode(self):
        """Test factory creates SeparateDirectoryStrategy for SEPARATE mode."""
        settings = Settings(OUTPUT_MODE="A")

        strategy = OutputStrategyFactory.create(OutputMode.SEPARATE, settings)

        assert isinstance(strategy, SeparateDirectoryStrategy)

    def test_create_shared_strategy_from_outputmode(self):
        """Test factory creates SharedDirectoryStrategy for SHARED mode."""
        settings = Settings(OUTPUT_MODE="B")

        strategy = OutputStrategyFactory.create(OutputMode.SHARED, settings)

        assert isinstance(strategy, SharedDirectoryStrategy)

    def test_create_separate_strategy_from_string(self):
        """Test factory creates SeparateDirectoryStrategy from string 'A'."""
        settings = Settings(OUTPUT_MODE="A")

        strategy = OutputStrategyFactory.create("A", settings)

        assert isinstance(strategy, SeparateDirectoryStrategy)

    def test_create_shared_strategy_from_string(self):
        """Test factory creates SharedDirectoryStrategy from string 'B'."""
        settings = Settings(OUTPUT_MODE="B")

        strategy = OutputStrategyFactory.create("B", settings)

        assert isinstance(strategy, SharedDirectoryStrategy)

    def test_create_with_invalid_mode(self):
        """Test factory raises error for invalid mode."""
        settings = Settings()

        with pytest.raises(ValueError, match="Invalid output mode"):
            OutputStrategyFactory.create("C", settings)

    def test_strategy_functionality_from_factory(self):
        """Test that strategy created by factory works correctly."""
        settings = Settings(OUTPUT_MODE="A")
        strategy = OutputStrategyFactory.create(OutputMode.SEPARATE, settings)

        result = strategy.get_output_path(
            episode_id=10,
            camera="cam_high",
            frame_id=5,
            output_dir=Path("/test")
        )

        expected = Path("/test/observation.images.cam_high/episode_000010_frame_000005.png")
        assert result == expected
