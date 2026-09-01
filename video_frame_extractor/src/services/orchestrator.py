"""Orchestration service for coordinating the video frame extraction pipeline."""

import tempfile
import time
from pathlib import Path
from typing import List, Union

from src.core.models import OutputMode, ProcessingResult
from src.repositories.file_repository import FileRepository
from src.services.episode_service import EpisodeService
from src.services.image_service import ImageService
from src.services.output_strategy import OutputStrategy
from src.services.video_service import VideoService


class Orchestrator:
    """Main orchestration service for the frame extraction pipeline."""

    def __init__(
        self,
        episode_service: EpisodeService,
        video_service: VideoService,
        image_service: ImageService,
        file_repository: FileRepository,
        output_strategy: OutputStrategy
    ):
        """Initialize Orchestrator.

        Args:
            episode_service: Service for episode discovery and management
            video_service: Service for video analysis and frame extraction
            image_service: Service for image resizing
            file_repository: Repository for filesystem operations
            output_strategy: Strategy for output path generation
        """
        self.episode_service = episode_service
        self.video_service = video_service
        self.image_service = image_service
        self.file_repository = file_repository
        self.output_strategy = output_strategy

    def process_episodes(
        self,
        input_dir: Path,
        output_dir: Path,
        mode: Union[str, OutputMode]
    ) -> List[ProcessingResult]:
        """Process all episodes in the input directory.

        Coordinates the full extraction pipeline:
        1. Discover episodes from input directory
        2. For each episode:
           a. Analyze video metadata
           b. Validate frame counts
           c. Extract frames from all cameras
           d. Resize and save frames to output directory
        3. Return processing results for all episodes

        Args:
            input_dir: Directory containing episode folders
            output_dir: Directory where processed frames should be saved
            mode: Output mode (OutputMode enum or string 'A'/'B')

        Returns:
            List of ProcessingResult objects, one per episode
        """
        # Convert string mode to OutputMode if needed
        if isinstance(mode, str):
            if mode == "A":
                mode = OutputMode.SEPARATE
            elif mode == "B":
                mode = OutputMode.SHARED
            else:
                raise ValueError(f"Invalid output mode: {mode}")

        # Discover all episodes
        episodes = self.episode_service.discover_episodes(input_dir)

        # Process each episode
        results = []
        for episode in episodes:
            result = self._process_single_episode(episode, output_dir, mode)
            results.append(result)

        return results

    def _process_single_episode(
        self,
        episode,
        output_dir: Path,
        mode: OutputMode
    ) -> ProcessingResult:
        """Process a single episode.

        Args:
            episode: EpisodeMetadata for the episode to process
            output_dir: Output directory for processed frames
            mode: Output mode

        Returns:
            ProcessingResult for this episode
        """
        start_time = time.time()
        warnings = []
        errors = []
        total_frames_extracted = 0

        try:
            # Step 1: Analyze video metadata
            video_infos = self.video_service.analyze_cameras(episode.cameras)
            episode.video_infos = video_infos

            # Step 2: Validate frame counts
            validation_result = self.video_service.validate_frame_counts(video_infos)

            # Add validation warnings
            warnings.extend(validation_result.warnings)

            # If validation fails, return error result
            if not validation_result.is_valid:
                errors.extend(validation_result.errors)
                return ProcessingResult(
                    episode_id=episode.episode_id,
                    success=False,
                    frames_extracted=0,
                    warnings=warnings,
                    errors=[f"Video validation failed: {'; '.join(validation_result.errors)}"],
                    processing_time=time.time() - start_time
                )

            # Step 3: Create output directory structure
            self.file_repository.create_output_structure(
                output_dir,
                mode,
                episode.episode_id
            )

            # Step 4: Extract and process frames for each camera
            camera_dict = episode.cameras.to_dict()
            for camera_name, video_path in camera_dict.items():
                try:
                    frames_count = self._process_camera(
                        episode.episode_id,
                        camera_name,
                        video_path,
                        output_dir,
                        validation_result.min_frame_count
                    )
                    total_frames_extracted += frames_count
                except Exception as e:
                    error_msg = f"Failed to process camera {camera_name}: {str(e)}"
                    errors.append(error_msg)

            # Determine success
            success = len(errors) == 0 and total_frames_extracted > 0

            return ProcessingResult(
                episode_id=episode.episode_id,
                success=success,
                frames_extracted=total_frames_extracted,
                warnings=warnings,
                errors=errors,
                processing_time=time.time() - start_time
            )

        except Exception as e:
            # Handle unexpected errors
            return ProcessingResult(
                episode_id=episode.episode_id,
                success=False,
                frames_extracted=0,
                warnings=warnings,
                errors=[f"Unexpected error: {str(e)}"],
                processing_time=time.time() - start_time
            )

    def _process_camera(
        self,
        episode_id: int,
        camera_name: str,
        video_path: Path,
        output_dir: Path,
        max_frames: int
    ) -> int:
        """Process a single camera video.

        Args:
            episode_id: Episode identifier
            camera_name: Camera name
            video_path: Path to the video file
            output_dir: Base output directory
            max_frames: Maximum number of frames to process

        Returns:
            Number of frames successfully processed
        """
        # Create temporary directory for extracted frames
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # Step 1: Extract all frames to temporary directory
            frames_extracted = self.video_service.extract_all_frames(
                video_path,
                temp_path
            )

            # Step 2: Generate output paths for resized frames
            output_paths = []
            for frame_id in range(min(frames_extracted, max_frames)):
                output_path = self.output_strategy.get_output_path(
                    episode_id,
                    camera_name,
                    frame_id,
                    output_dir
                )
                output_paths.append(output_path)

            # Step 3: Batch resize frames
            resized_count = self.image_service.batch_resize(
                temp_path,
                output_paths,
                max_frames
            )

            return resized_count
