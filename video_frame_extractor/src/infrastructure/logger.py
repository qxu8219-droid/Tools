"""Logger configuration with dual output (file + console) handlers."""

import logging
from pathlib import Path
from datetime import datetime
from src.config.settings import Settings


def setup_logger(settings: Settings) -> logging.Logger:
    """Configure logging with file and console handlers.

    Args:
        settings: Application settings containing logging configuration

    Returns:
        Configured logging.Logger instance

    The logger will:
    - Write logs to a file in settings.LOG_DIR with timestamp in filename
    - Output logs to console
    - Use the log level, format, and date format from settings
    """
    # Create logger
    logger = logging.getLogger("video_frame_extractor")

    # Clear existing handlers to prevent duplicates on multiple calls
    if logger.handlers:
        logger.handlers.clear()

    # Set log level
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logger.setLevel(log_level)

    # Create formatter
    formatter = logging.Formatter(
        fmt=settings.LOG_FORMAT,
        datefmt=settings.LOG_DATE_FORMAT
    )

    # Ensure log directory exists
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Create file handler with timestamp in filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = settings.LOG_DIR / f"video_frame_extractor_{timestamp}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Prevent propagation to root logger
    logger.propagate = False

    return logger
