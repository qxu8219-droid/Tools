"""Main entry point for video frame extractor."""

import sys
from pathlib import Path
from typing import Tuple

from src.cli.commands import parse_arguments
from src.config.settings import Settings
from src.infrastructure.ffmpeg_wrapper import FFmpegWrapper
from src.infrastructure.logger import setup_logger
from src.repositories.file_repository import FileRepository
from src.services.episode_service import EpisodeService
from src.services.image_service import ImageService
from src.services.orchestrator import Orchestrator
from src.services.output_strategy import OutputStrategyFactory
from src.services.video_service import VideoService


def wire_dependencies(mode: str) -> Tuple[Orchestrator, Settings]:
    """Wire all dependencies and create orchestrator.

    Args:
        mode: Output mode ('A' or 'B')

    Returns:
        Tuple of (Orchestrator, Settings)
    """
    # Load settings
    settings = Settings()

    # Create infrastructure services
    ffmpeg_path = settings.FFMPEG_PATH if settings.FFMPEG_PATH else "ffmpeg"
    ffprobe_path = settings.FFPROBE_PATH if settings.FFPROBE_PATH else "ffprobe"
    ffmpeg = FFmpegWrapper(ffmpeg_path=ffmpeg_path, ffprobe_path=ffprobe_path)

    # Create repository
    file_repo = FileRepository(settings)

    # Create domain services
    episode_service = EpisodeService(file_repo, list(settings.CAMERA_NAMES))
    video_service = VideoService(ffmpeg)
    image_service = ImageService(settings.TARGET_SIZE)

    # Create output strategy
    output_strategy = OutputStrategyFactory.create(mode, settings)

    # Create orchestrator with all dependencies
    orchestrator = Orchestrator(
        episode_service,
        video_service,
        image_service,
        file_repo,
        output_strategy
    )

    return orchestrator, settings


def main() -> int:
    """Main entry point for the application.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        # Parse command line arguments
        args = parse_arguments()

        # Wire dependencies
        orchestrator, settings = wire_dependencies(args.mode)

        # Setup logger
        logger = setup_logger(settings)

        # Log start
        logger.info("Starting video frame extraction pipeline")
        logger.info(f"Input directory: {args.input}")
        logger.info(f"Output directory: {args.output}")
        logger.info(f"Output mode: {args.mode}")
        logger.info(f"Workers: {args.workers}")

        # Process episodes
        results = orchestrator.process_episodes(
            args.input,
            args.output,
            args.mode
        )

        # Log results
        total_episodes = len(results)
        successful_episodes = sum(1 for r in results if r.success)
        failed_episodes = total_episodes - successful_episodes
        total_frames = sum(r.frames_extracted for r in results)

        logger.info(f"Processing complete: {successful_episodes}/{total_episodes} episodes succeeded")
        logger.info(f"Total frames extracted: {total_frames}")

        # Log detailed results for each episode
        for result in results:
            if result.success:
                logger.info(
                    f"Episode {result.episode_id}: SUCCESS - "
                    f"{result.frames_extracted} frames in {result.processing_time:.2f}s"
                )
            else:
                logger.error(
                    f"Episode {result.episode_id}: FAILED - {result.processing_time:.2f}s"
                )

            # Log warnings
            for warning in result.warnings:
                logger.warning(f"Episode {result.episode_id}: {warning}")

            # Log errors
            for error in result.errors:
                logger.error(f"Episode {result.episode_id}: {error}")

        # Return exit code based on results
        if failed_episodes > 0:
            logger.error(f"Pipeline completed with {failed_episodes} failed episode(s)")
            return 1
        else:
            logger.info("Pipeline completed successfully")
            return 0

    except Exception as e:
        # Handle unexpected errors
        try:
            # Try to log if logger is available
            logger.error(f"Fatal error: {e}", exc_info=True)
        except:
            # Logger not available, print to stderr
            print(f"Fatal error: {e}", file=sys.stderr)

        return 1


if __name__ == "__main__":
    sys.exit(main())
