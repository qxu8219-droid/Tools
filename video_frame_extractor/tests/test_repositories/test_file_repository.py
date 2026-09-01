"""Tests for FileRepository."""

import pytest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.config.settings import Settings
from src.core.models import OutputMode
from src.repositories.file_repository import FileRepository


class TestFileRepository:
    """Test suite for FileRepository."""

    @pytest.fixture
    def settings(self):
        """Create test settings."""
        return Settings()

    @pytest.fixture
    def repository(self, settings):
        """Create FileRepository instance."""
        return FileRepository(settings)

    @pytest.fixture
    def temp_episode_structure(self):
        """Create temporary episode directory structure."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # Create episode directories
            ep0 = root / "episode_0"
            ep0.mkdir()

            ep1 = root / "episode_1"
            ep1.mkdir()

            # Create non-episode directories/files
            (root / "not_an_episode").mkdir()
            (root / "some_file.txt").touch()

            yield root

    def test_init(self, settings):
        """Test FileRepository initialization."""
        repo = FileRepository(settings)
        assert repo.settings == settings

    def test_scan_episodes_empty_directory(self, repository):
        """Test scanning empty directory returns empty list."""
        with TemporaryDirectory() as tmpdir:
            episodes = repository.scan_episodes(Path(tmpdir))
            assert episodes == []

    def test_scan_episodes_finds_episode_directories(self, repository, temp_episode_structure):
        """Test scanning finds episode directories."""
        episodes = repository.scan_episodes(temp_episode_structure)

        assert len(episodes) == 2
        episode_names = [ep.name for ep in episodes]
        assert "episode_0" in episode_names
        assert "episode_1" in episode_names

    def test_scan_episodes_ignores_non_episode_directories(self, repository, temp_episode_structure):
        """Test scanning ignores non-episode directories."""
        episodes = repository.scan_episodes(temp_episode_structure)
        episode_names = [ep.name for ep in episodes]
        assert "not_an_episode" not in episode_names

    def test_scan_episodes_sorted_by_episode_number(self, repository):
        """Test episodes are sorted by episode number."""
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "episode_5").mkdir()
            (root / "episode_1").mkdir()
            (root / "episode_10").mkdir()
            (root / "episode_2").mkdir()

            episodes = repository.scan_episodes(root)
            episode_numbers = [int(ep.name.split("_")[1]) for ep in episodes]
            assert episode_numbers == [1, 2, 5, 10]

    def test_scan_episodes_nonexistent_path(self, repository):
        """Test scanning nonexistent path raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            repository.scan_episodes(Path("/nonexistent/path"))

    def test_create_output_structure_mode_a(self, repository):
        """Test creating output structure for Mode A (SEPARATE)."""
        with TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "output"
            repository.create_output_structure(output_dir, OutputMode.SEPARATE, episode_id=0)

            assert output_dir.exists()
            assert (output_dir / "observation.images.cam_high").exists()
            assert (output_dir / "observation.images.cam_high_right").exists()
            assert (output_dir / "observation.images.cam_left_wrist").exists()
            assert (output_dir / "observation.images.cam_right_wrist").exists()

    def test_create_output_structure_mode_b(self, repository):
        """Test creating output structure for Mode B (SHARED)."""
        with TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "output"
            repository.create_output_structure(output_dir, OutputMode.SHARED, episode_id=0)

            assert output_dir.exists()
            # Mode B should create a single shared directory
            subdirs = list(output_dir.iterdir())
            assert len(subdirs) == 0  # Just the parent directory, no subdirs

    def test_create_output_structure_existing_directory(self, repository):
        """Test creating output structure with existing directory doesn't fail."""
        with TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "output"
            output_dir.mkdir()

            # Should not raise error
            repository.create_output_structure(output_dir, OutputMode.SEPARATE, episode_id=0)
            assert output_dir.exists()

    def test_create_output_structure_uses_camera_names_from_settings(self):
        """Test that create_output_structure uses camera names from settings."""
        custom_settings = Settings()
        custom_settings.CAMERA_NAMES = ("cam1", "cam2", "cam3")
        repository = FileRepository(custom_settings)

        with TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "output"
            repository.create_output_structure(output_dir, OutputMode.SEPARATE, episode_id=1)

            assert (output_dir / "observation.images.cam1").exists()
            assert (output_dir / "observation.images.cam2").exists()
            assert (output_dir / "observation.images.cam3").exists()
            assert not (output_dir / "observation.images.cam_high").exists()
