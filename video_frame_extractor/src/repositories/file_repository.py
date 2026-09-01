"""File repository for episode scanning and output directory management."""

from pathlib import Path
from typing import List

from src.config.settings import Settings
from src.core.models import OutputMode


class FileRepository:
    """Repository for filesystem operations."""

    def __init__(self, settings: Settings):
        """Initialize FileRepository.

        Args:
            settings: Application settings
        """
        self.settings = settings

    def scan_episodes(self, root_path: Path) -> List[Path]:
        """Scan directory for episode folders.

        Args:
            root_path: Root directory to scan

        Returns:
            List of episode directory paths sorted by episode number

        Raises:
            FileNotFoundError: If root_path does not exist
        """
        if not root_path.exists():
            raise FileNotFoundError(f"Path does not exist: {root_path}")

        # Find all directories matching episode_* pattern
        episodes = [
            path for path in root_path.iterdir()
            if path.is_dir() and path.name.startswith("episode_")
        ]

        # Sort by episode number
        def get_episode_number(path: Path) -> int:
            try:
                return int(path.name.split("_")[1])
            except (IndexError, ValueError):
                return 0

        episodes.sort(key=get_episode_number)

        return episodes

    def create_output_structure(self, output_dir: Path, mode: OutputMode, episode_id: int = None) -> None:
        """Create output directory structure based on mode.

        Args:
            output_dir: Output directory path
            mode: Output mode (SEPARATE or SHARED)
            episode_id: Episode ID (optional, used for SEPARATE mode organization)
        """
        # Create main output directory
        output_dir.mkdir(parents=True, exist_ok=True)

        # For Mode A (SEPARATE), create subdirectories for each camera
        if mode == OutputMode.SEPARATE:
            for camera_name in self.settings.CAMERA_NAMES:
                # Add observation.images. prefix to match output strategy
                camera_dir = output_dir / f"observation.images.{camera_name}"
                camera_dir.mkdir(parents=True, exist_ok=True)

        # For Mode B (SHARED), just the main directory is needed
        # (all frames will be in the same directory)
