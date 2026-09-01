"""Episode discovery and management service."""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.core.models import CameraSet, EpisodeMetadata
from src.repositories.file_repository import FileRepository


class EpisodeService:
    """Service for discovering and managing episodes."""

    def __init__(self, file_repo: FileRepository, camera_names: List[str]):
        """Initialize EpisodeService.

        Args:
            file_repo: FileRepository instance for filesystem operations
            camera_names: List of camera names to look for
        """
        self.file_repo = file_repo
        self.camera_names = camera_names

    def discover_episodes(self, input_dir: Path) -> List[EpisodeMetadata]:
        """Discover and parse episodes from input directory.

        Scans for episode directories, extracts session timestamps,
        filters incomplete episodes, sorts by timestamp, and reassigns
        sequential IDs starting from 0.

        Args:
            input_dir: Directory containing episode folders

        Returns:
            List of EpisodeMetadata sorted by session timestamp

        Raises:
            FileNotFoundError: If input_dir does not exist
        """
        # Scan for episode directories
        episode_dirs = self.file_repo.scan_episodes(input_dir)

        # Parse each episode
        parsed_episodes = []
        for episode_dir in episode_dirs:
            metadata = self._parse_episode(episode_dir)
            if metadata is not None:
                parsed_episodes.append(metadata)

        # Filter out incomplete episodes (missing camera files)
        complete_episodes = [
            ep for ep in parsed_episodes
            if ep.cameras.is_complete()
        ]

        # Sort by session timestamp
        complete_episodes.sort(key=lambda ep: ep.session_timestamp)

        # Reassign sequential IDs starting from 0
        for idx, episode in enumerate(complete_episodes):
            episode.episode_id = idx

        return complete_episodes

    def _parse_episode(self, episode_dir: Path) -> Optional[EpisodeMetadata]:
        """Parse episode directory to extract metadata.

        Args:
            episode_dir: Path to episode directory

        Returns:
            EpisodeMetadata if parsing successful, None otherwise
        """
        # Extract episode ID from directory name (episode_XXX)
        try:
            episode_id = int(episode_dir.name.split("_")[1])
        except (IndexError, ValueError):
            return None

        # Find session directory (session_YYYYMMDD_HHMMSS)
        session_dirs = [
            d for d in episode_dir.iterdir()
            if d.is_dir() and d.name.startswith("session_")
        ]

        if not session_dirs:
            return None

        # Use the first session directory found
        session_dir = session_dirs[0]

        # Parse session timestamp
        session_timestamp = self._parse_session_timestamp(session_dir.name)
        if session_timestamp is None:
            return None

        # Build camera set
        cameras = self._build_camera_set(session_dir)

        # Create and return metadata
        metadata = EpisodeMetadata(
            episode_id=episode_id,
            original_path=episode_dir,
            session_timestamp=session_timestamp,
            cameras=cameras,
            video_infos=None  # Will be populated later by video validation
        )

        return metadata

    def _parse_session_timestamp(self, session_name: str) -> Optional[datetime]:
        """Parse session timestamp from directory name.

        Args:
            session_name: Session directory name (session_YYYYMMDD_HHMMSS)

        Returns:
            datetime object if parsing successful, None otherwise
        """
        try:
            # Expected format: session_YYYYMMDD_HHMMSS
            parts = session_name.split("_")
            if len(parts) != 3 or parts[0] != "session":
                return None

            date_str = parts[1]  # YYYYMMDD
            time_str = parts[2]  # HHMMSS

            if len(date_str) != 8 or len(time_str) != 6:
                return None

            year = int(date_str[0:4])
            month = int(date_str[4:6])
            day = int(date_str[6:8])

            hour = int(time_str[0:2])
            minute = int(time_str[2:4])
            second = int(time_str[4:6])

            return datetime(year, month, day, hour, minute, second)

        except (ValueError, IndexError):
            return None

    def _build_camera_set(self, session_dir: Path) -> CameraSet:
        """Build CameraSet from session directory.

        Args:
            session_dir: Path to session directory

        Returns:
            CameraSet with paths to camera video files
        """
        # Build camera paths dynamically from self.camera_names
        camera_paths = {
            camera_name: session_dir / f"{camera_name}.mp4"
            for camera_name in self.camera_names
        }

        return CameraSet(
            cam_high=camera_paths["cam_high"],
            cam_high_right=camera_paths["cam_high_right"],
            cam_left_wrist=camera_paths["cam_left_wrist"],
            cam_right_wrist=camera_paths["cam_right_wrist"],
        )
