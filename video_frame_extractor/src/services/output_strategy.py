"""Output strategy pattern for frame extraction."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Union

from src.core.models import OutputMode
from src.config.settings import Settings


class OutputStrategy(ABC):
    """Abstract base class for output path generation strategies."""

    @abstractmethod
    def get_output_path(
        self,
        episode_id: int,
        camera: str,
        frame_id: int,
        output_dir: Path
    ) -> Path:
        """Generate output path for a frame.

        Args:
            episode_id: Episode identifier
            camera: Camera name
            frame_id: Frame identifier
            output_dir: Base output directory

        Returns:
            Path: Complete path for the output frame
        """
        pass


class SeparateDirectoryStrategy(OutputStrategy):
    """Strategy for SEPARATE output mode.

    Each camera gets its own subdirectory within the output directory.
    Path format: {output_dir}/{camera}/episode_{episode_id:06d}_frame_{frame_id:06d}.png
    """

    def get_output_path(
        self,
        episode_id: int,
        camera: str,
        frame_id: int,
        output_dir: Path
    ) -> Path:
        """Generate output path with camera-specific subdirectory."""
        filename = f"episode_{episode_id:06d}_frame_{frame_id:06d}.png"
        # Add observation.images. prefix to camera directory name
        camera_dir = f"observation.images.{camera}"
        return output_dir / camera_dir / filename


class SharedDirectoryStrategy(OutputStrategy):
    """Strategy for SHARED output mode.

    All cameras share the same output directory.
    Path format: {output_dir}/episode_{episode_id:06d}_{camera}_frame_{frame_id:06d}.png
    """

    def get_output_path(
        self,
        episode_id: int,
        camera: str,
        frame_id: int,
        output_dir: Path
    ) -> Path:
        """Generate output path in shared directory."""
        filename = f"episode_{episode_id:06d}_{camera}_frame_{frame_id:06d}.png"
        return output_dir / filename


class OutputStrategyFactory:
    """Factory for creating output strategy instances."""

    @staticmethod
    def create(mode: Union[str, OutputMode], settings: Settings) -> OutputStrategy:
        """Create an output strategy based on the mode.

        Args:
            mode: Output mode (OutputMode enum or string 'A'/'B')
            settings: Application settings

        Returns:
            OutputStrategy: Appropriate strategy instance

        Raises:
            ValueError: If mode is invalid
        """
        # Convert string to OutputMode if needed
        if isinstance(mode, str):
            if mode == "A":
                mode = OutputMode.SEPARATE
            elif mode == "B":
                mode = OutputMode.SHARED
            else:
                raise ValueError(f"Invalid output mode: {mode}")

        # Create strategy based on mode
        if mode == OutputMode.SEPARATE:
            return SeparateDirectoryStrategy()
        elif mode == OutputMode.SHARED:
            return SharedDirectoryStrategy()
        else:
            raise ValueError(f"Invalid output mode: {mode}")
