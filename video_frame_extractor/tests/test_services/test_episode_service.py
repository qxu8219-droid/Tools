"""Tests for EpisodeService."""

import pytest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from src.config.settings import Settings
from src.core.models import CameraSet, EpisodeMetadata
from src.repositories.file_repository import FileRepository
from src.services.episode_service import EpisodeService


class TestEpisodeService:
    """Test suite for EpisodeService."""

    @pytest.fixture
    def settings(self):
        """Create test settings."""
        return Settings()

    @pytest.fixture
    def file_repo(self, settings):
        """Create FileRepository instance."""
        return FileRepository(settings)

    @pytest.fixture
    def camera_names(self):
        """Return standard camera names."""
        return ["cam_high", "cam_high_right", "cam_left_wrist", "cam_right_wrist"]

    @pytest.fixture
    def service(self, file_repo, camera_names):
        """Create EpisodeService instance."""
        return EpisodeService(file_repo, camera_names)

    @pytest.fixture
    def temp_episode_with_videos(self):
        """Create temporary episode structure with video files."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # Create episode with session timestamp
            ep0 = root / "episode_0" / "session_20260830_120000"
            ep0.mkdir(parents=True)

            # Create all camera video files
            (ep0 / "cam_high.mp4").touch()
            (ep0 / "cam_high_right.mp4").touch()
            (ep0 / "cam_left_wrist.mp4").touch()
            (ep0 / "cam_right_wrist.mp4").touch()

            yield root

    @pytest.fixture
    def temp_multiple_episodes(self):
        """Create multiple episodes with different timestamps."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # Episode 0 - later timestamp
            ep0 = root / "episode_0" / "session_20260830_150000"
            ep0.mkdir(parents=True)
            (ep0 / "cam_high.mp4").touch()
            (ep0 / "cam_high_right.mp4").touch()
            (ep0 / "cam_left_wrist.mp4").touch()
            (ep0 / "cam_right_wrist.mp4").touch()

            # Episode 1 - earlier timestamp
            ep1 = root / "episode_1" / "session_20260830_100000"
            ep1.mkdir(parents=True)
            (ep1 / "cam_high.mp4").touch()
            (ep1 / "cam_high_right.mp4").touch()
            (ep1 / "cam_left_wrist.mp4").touch()
            (ep1 / "cam_right_wrist.mp4").touch()

            # Episode 2 - middle timestamp
            ep2 = root / "episode_2" / "session_20260830_120000"
            ep2.mkdir(parents=True)
            (ep2 / "cam_high.mp4").touch()
            (ep2 / "cam_high_right.mp4").touch()
            (ep2 / "cam_left_wrist.mp4").touch()
            (ep2 / "cam_right_wrist.mp4").touch()

            yield root

    @pytest.fixture
    def temp_incomplete_episodes(self):
        """Create episodes with missing video files."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # Complete episode
            ep0 = root / "episode_0" / "session_20260830_120000"
            ep0.mkdir(parents=True)
            (ep0 / "cam_high.mp4").touch()
            (ep0 / "cam_high_right.mp4").touch()
            (ep0 / "cam_left_wrist.mp4").touch()
            (ep0 / "cam_right_wrist.mp4").touch()

            # Incomplete episode (missing cam_right_wrist)
            ep1 = root / "episode_1" / "session_20260830_150000"
            ep1.mkdir(parents=True)
            (ep1 / "cam_high.mp4").touch()
            (ep1 / "cam_high_right.mp4").touch()
            (ep1 / "cam_left_wrist.mp4").touch()

            # Complete episode
            ep2 = root / "episode_2" / "session_20260830_180000"
            ep2.mkdir(parents=True)
            (ep2 / "cam_high.mp4").touch()
            (ep2 / "cam_high_right.mp4").touch()
            (ep2 / "cam_left_wrist.mp4").touch()
            (ep2 / "cam_right_wrist.mp4").touch()

            yield root

    def test_init(self, file_repo, camera_names):
        """Test EpisodeService initialization."""
        service = EpisodeService(file_repo, camera_names)
        assert service.file_repo == file_repo
        assert service.camera_names == camera_names

    def test_discover_episodes_empty_directory(self, service):
        """Test discovering episodes in empty directory."""
        with TemporaryDirectory() as tmpdir:
            episodes = service.discover_episodes(Path(tmpdir))
            assert episodes == []

    def test_discover_episodes_single_episode(self, service, temp_episode_with_videos):
        """Test discovering a single episode."""
        episodes = service.discover_episodes(temp_episode_with_videos)

        assert len(episodes) == 1
        assert episodes[0].episode_id == 0
        assert episodes[0].session_timestamp == datetime(2026, 8, 30, 12, 0, 0)
        assert episodes[0].cameras.cam_high.name == "cam_high.mp4"
        assert episodes[0].cameras.is_complete()

    def test_discover_episodes_sorts_by_timestamp(self, service, temp_multiple_episodes):
        """Test that episodes are sorted by session timestamp."""
        episodes = service.discover_episodes(temp_multiple_episodes)

        assert len(episodes) == 3
        # Should be sorted by timestamp, so episode IDs reassigned as 0, 1, 2
        assert episodes[0].episode_id == 0
        assert episodes[0].session_timestamp == datetime(2026, 8, 30, 10, 0, 0)

        assert episodes[1].episode_id == 1
        assert episodes[1].session_timestamp == datetime(2026, 8, 30, 12, 0, 0)

        assert episodes[2].episode_id == 2
        assert episodes[2].session_timestamp == datetime(2026, 8, 30, 15, 0, 0)

    def test_discover_episodes_filters_incomplete(self, service, temp_incomplete_episodes):
        """Test that incomplete episodes are filtered out."""
        episodes = service.discover_episodes(temp_incomplete_episodes)

        # Should only have 2 complete episodes
        assert len(episodes) == 2
        assert episodes[0].episode_id == 0
        assert episodes[1].episode_id == 1

    def test_discover_episodes_reassigns_sequential_ids(self, service, temp_incomplete_episodes):
        """Test that episode IDs are reassigned sequentially starting from 0."""
        episodes = service.discover_episodes(temp_incomplete_episodes)

        # Original episode_0 and episode_2 should become 0 and 1
        assert episodes[0].episode_id == 0
        assert episodes[1].episode_id == 1

    def test_parse_episode_valid(self, service, temp_episode_with_videos):
        """Test parsing a valid episode."""
        episode_dir = temp_episode_with_videos / "episode_0"
        metadata = service._parse_episode(episode_dir)

        assert metadata is not None
        assert metadata.session_timestamp == datetime(2026, 8, 30, 12, 0, 0)
        assert metadata.original_path == episode_dir
        assert metadata.cameras.is_complete()

    def test_parse_episode_no_session_directory(self, service):
        """Test parsing episode without session directory returns None."""
        with TemporaryDirectory() as tmpdir:
            episode_dir = Path(tmpdir) / "episode_0"
            episode_dir.mkdir()

            metadata = service._parse_episode(episode_dir)
            assert metadata is None

    def test_parse_episode_invalid_session_format(self, service):
        """Test parsing episode with invalid session format returns None."""
        with TemporaryDirectory() as tmpdir:
            episode_dir = Path(tmpdir) / "episode_0"
            session_dir = episode_dir / "invalid_format"
            session_dir.mkdir(parents=True)

            metadata = service._parse_episode(episode_dir)
            assert metadata is None

    def test_parse_episode_missing_camera_files(self, service):
        """Test parsing episode with missing camera files."""
        with TemporaryDirectory() as tmpdir:
            episode_dir = Path(tmpdir) / "episode_0"
            session_dir = episode_dir / "session_20260830_120000"
            session_dir.mkdir(parents=True)

            # Only create some camera files
            (session_dir / "cam_high.mp4").touch()
            (session_dir / "cam_high_right.mp4").touch()

            metadata = service._parse_episode(episode_dir)

            # Should still return metadata but cameras.is_complete() will be False
            assert metadata is not None
            assert not metadata.cameras.is_complete()

    def test_parse_episode_extracts_episode_number(self, service, temp_episode_with_videos):
        """Test that parse_episode extracts episode number from directory name."""
        with TemporaryDirectory() as tmpdir:
            episode_dir = Path(tmpdir) / "episode_42"
            session_dir = episode_dir / "session_20260830_120000"
            session_dir.mkdir(parents=True)

            (session_dir / "cam_high.mp4").touch()
            (session_dir / "cam_high_right.mp4").touch()
            (session_dir / "cam_left_wrist.mp4").touch()
            (session_dir / "cam_right_wrist.mp4").touch()

            metadata = service._parse_episode(episode_dir)

            assert metadata is not None
            assert metadata.episode_id == 42

    def test_discover_episodes_nonexistent_path(self, service):
        """Test discovering episodes with nonexistent path raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            service.discover_episodes(Path("/nonexistent/path"))
