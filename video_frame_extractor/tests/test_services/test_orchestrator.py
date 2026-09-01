"""Tests for orchestrator service."""

import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
import pytest

from src.services.orchestrator import Orchestrator
from src.core.models import (
    EpisodeMetadata,
    CameraSet,
    VideoInfo,
    ValidationResult,
    ProcessingResult,
    OutputMode
)
from datetime import datetime


@pytest.fixture
def mock_episode_service():
    """Create mock EpisodeService."""
    service = Mock()
    return service


@pytest.fixture
def mock_video_service():
    """Create mock VideoService."""
    service = Mock()
    return service


@pytest.fixture
def mock_image_service():
    """Create mock ImageService."""
    service = Mock()
    return service


@pytest.fixture
def mock_file_repository():
    """Create mock FileRepository."""
    repo = Mock()
    return repo


@pytest.fixture
def mock_output_strategy():
    """Create mock OutputStrategy."""
    strategy = Mock()
    return strategy


@pytest.fixture
def orchestrator(
    mock_episode_service,
    mock_video_service,
    mock_image_service,
    mock_file_repository,
    mock_output_strategy
):
    """Create Orchestrator instance with mocked dependencies."""
    return Orchestrator(
        episode_service=mock_episode_service,
        video_service=mock_video_service,
        image_service=mock_image_service,
        file_repository=mock_file_repository,
        output_strategy=mock_output_strategy
    )


def test_orchestrator_initialization(orchestrator):
    """Test that Orchestrator initializes correctly."""
    assert orchestrator.episode_service is not None
    assert orchestrator.video_service is not None
    assert orchestrator.image_service is not None
    assert orchestrator.file_repository is not None
    assert orchestrator.output_strategy is not None


def test_process_episodes_empty_directory(orchestrator, mock_episode_service):
    """Test processing when no episodes are found."""
    mock_episode_service.discover_episodes.return_value = []

    with tempfile.TemporaryDirectory() as temp_dir:
        input_dir = Path(temp_dir) / "inputs"
        output_dir = Path(temp_dir) / "outputs"
        input_dir.mkdir()
        output_dir.mkdir()

        results = orchestrator.process_episodes(input_dir, output_dir, OutputMode.SEPARATE)

        assert isinstance(results, list)
        assert len(results) == 0
        mock_episode_service.discover_episodes.assert_called_once_with(input_dir)


def test_process_episodes_single_episode_success(
    orchestrator,
    mock_episode_service,
    mock_video_service,
    mock_image_service,
    mock_file_repository,
    mock_output_strategy
):
    """Test successful processing of a single episode."""
    # Setup mock episode
    camera_set = CameraSet(
        cam_high=Path("/fake/cam_high.mp4"),
        cam_high_right=Path("/fake/cam_high_right.mp4"),
        cam_left_wrist=Path("/fake/cam_left_wrist.mp4"),
        cam_right_wrist=Path("/fake/cam_right_wrist.mp4")
    )
    episode = EpisodeMetadata(
        episode_id=0,
        original_path=Path("/fake/episode_0"),
        session_timestamp=datetime(2024, 1, 1, 10, 0, 0),
        cameras=camera_set,
        video_infos=None
    )
    mock_episode_service.discover_episodes.return_value = [episode]

    # Setup mock video info
    video_infos = {
        "cam_high": VideoInfo(Path("/fake/cam_high.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_high_right": VideoInfo(Path("/fake/cam_high_right.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_left_wrist": VideoInfo(Path("/fake/cam_left_wrist.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_right_wrist": VideoInfo(Path("/fake/cam_right_wrist.mp4"), 1920, 1080, 30.0, 100, 3.33),
    }
    mock_video_service.analyze_cameras.return_value = video_infos

    # Setup validation result
    validation_result = ValidationResult(is_valid=True, min_frame_count=100)
    mock_video_service.validate_frame_counts.return_value = validation_result

    # Setup frame extraction
    mock_video_service.extract_all_frames.return_value = 100

    # Setup image resizing
    mock_image_service.batch_resize.return_value = 100

    # Setup output paths
    def get_output_path_side_effect(episode_id, camera, frame_id, output_dir):
        return output_dir / camera / f"episode_{episode_id:03d}_frame_{frame_id:06d}.png"

    mock_output_strategy.get_output_path.side_effect = get_output_path_side_effect

    with tempfile.TemporaryDirectory() as temp_dir:
        input_dir = Path(temp_dir) / "inputs"
        output_dir = Path(temp_dir) / "outputs"
        input_dir.mkdir()
        output_dir.mkdir()

        results = orchestrator.process_episodes(input_dir, output_dir, OutputMode.SEPARATE)

        assert len(results) == 1
        result = results[0]
        assert isinstance(result, ProcessingResult)
        assert result.episode_id == 0
        assert result.success is True
        assert result.frames_extracted == 400  # 4 cameras * 100 frames
        assert len(result.errors) == 0


def test_process_episodes_validation_failure(
    orchestrator,
    mock_episode_service,
    mock_video_service
):
    """Test processing when video validation fails."""
    # Setup mock episode
    camera_set = CameraSet(
        cam_high=Path("/fake/cam_high.mp4"),
        cam_high_right=Path("/fake/cam_high_right.mp4"),
        cam_left_wrist=Path("/fake/cam_left_wrist.mp4"),
        cam_right_wrist=Path("/fake/cam_right_wrist.mp4")
    )
    episode = EpisodeMetadata(
        episode_id=0,
        original_path=Path("/fake/episode_0"),
        session_timestamp=datetime(2024, 1, 1, 10, 0, 0),
        cameras=camera_set,
        video_infos=None
    )
    mock_episode_service.discover_episodes.return_value = [episode]

    # Setup mock video info
    video_infos = {
        "cam_high": VideoInfo(Path("/fake/cam_high.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_high_right": VideoInfo(Path("/fake/cam_high_right.mp4"), 1920, 1080, 30.0, 50, 1.67),
    }
    mock_video_service.analyze_cameras.return_value = video_infos

    # Setup validation failure
    validation_result = ValidationResult(
        is_valid=False,
        min_frame_count=50,
        errors=["Frame count mismatch too large"]
    )
    mock_video_service.validate_frame_counts.return_value = validation_result

    with tempfile.TemporaryDirectory() as temp_dir:
        input_dir = Path(temp_dir) / "inputs"
        output_dir = Path(temp_dir) / "outputs"
        input_dir.mkdir()
        output_dir.mkdir()

        results = orchestrator.process_episodes(input_dir, output_dir, OutputMode.SHARED)

        assert len(results) == 1
        result = results[0]
        assert result.success is False
        assert result.frames_extracted == 0
        assert len(result.errors) > 0
        assert "validation failed" in result.errors[0].lower()


def test_process_episodes_multiple_episodes(
    orchestrator,
    mock_episode_service,
    mock_video_service,
    mock_image_service,
    mock_file_repository,
    mock_output_strategy
):
    """Test processing multiple episodes."""
    # Setup mock episodes
    episodes = []
    for i in range(3):
        camera_set = CameraSet(
            cam_high=Path(f"/fake/ep{i}/cam_high.mp4"),
            cam_high_right=Path(f"/fake/ep{i}/cam_high_right.mp4"),
            cam_left_wrist=Path(f"/fake/ep{i}/cam_left_wrist.mp4"),
            cam_right_wrist=Path(f"/fake/ep{i}/cam_right_wrist.mp4")
        )
        episode = EpisodeMetadata(
            episode_id=i,
            original_path=Path(f"/fake/episode_{i}"),
            session_timestamp=datetime(2024, 1, i + 1, 10, 0, 0),
            cameras=camera_set,
            video_infos=None
        )
        episodes.append(episode)

    mock_episode_service.discover_episodes.return_value = episodes

    # Setup mock video info
    video_infos = {
        "cam_high": VideoInfo(Path("/fake/cam_high.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_high_right": VideoInfo(Path("/fake/cam_high_right.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_left_wrist": VideoInfo(Path("/fake/cam_left_wrist.mp4"), 1920, 1080, 30.0, 100, 3.33),
        "cam_right_wrist": VideoInfo(Path("/fake/cam_right_wrist.mp4"), 1920, 1080, 30.0, 100, 3.33),
    }
    mock_video_service.analyze_cameras.return_value = video_infos

    # Setup validation result
    validation_result = ValidationResult(is_valid=True, min_frame_count=100)
    mock_video_service.validate_frame_counts.return_value = validation_result

    # Setup frame extraction and resizing
    mock_video_service.extract_all_frames.return_value = 100
    mock_image_service.batch_resize.return_value = 100

    with tempfile.TemporaryDirectory() as temp_dir:
        input_dir = Path(temp_dir) / "inputs"
        output_dir = Path(temp_dir) / "outputs"
        input_dir.mkdir()
        output_dir.mkdir()

        results = orchestrator.process_episodes(input_dir, output_dir, OutputMode.SHARED)

        assert len(results) == 3
        for i, result in enumerate(results):
            assert result.episode_id == i
            assert result.success is True


def test_process_episodes_handles_exception(
    orchestrator,
    mock_episode_service,
    mock_video_service
):
    """Test that exceptions during processing are handled gracefully."""
    # Setup mock episode
    camera_set = CameraSet(
        cam_high=Path("/fake/cam_high.mp4"),
        cam_high_right=Path("/fake/cam_high_right.mp4"),
        cam_left_wrist=Path("/fake/cam_left_wrist.mp4"),
        cam_right_wrist=Path("/fake/cam_right_wrist.mp4")
    )
    episode = EpisodeMetadata(
        episode_id=0,
        original_path=Path("/fake/episode_0"),
        session_timestamp=datetime(2024, 1, 1, 10, 0, 0),
        cameras=camera_set,
        video_infos=None
    )
    mock_episode_service.discover_episodes.return_value = [episode]

    # Make analyze_cameras raise an exception
    mock_video_service.analyze_cameras.side_effect = Exception("FFmpeg error")

    with tempfile.TemporaryDirectory() as temp_dir:
        input_dir = Path(temp_dir) / "inputs"
        output_dir = Path(temp_dir) / "outputs"
        input_dir.mkdir()
        output_dir.mkdir()

        results = orchestrator.process_episodes(input_dir, output_dir, OutputMode.SEPARATE)

        assert len(results) == 1
        result = results[0]
        assert result.success is False
        assert result.frames_extracted == 0
        assert len(result.errors) > 0
