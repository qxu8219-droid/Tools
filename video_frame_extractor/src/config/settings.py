"""Application settings using pydantic-settings."""

from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional, Tuple


class Settings(BaseSettings):
    """Application configuration with environment variable support."""

    # Path configuration
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    INPUT_DIR: Path = DATA_DIR / "inputs"
    OUTPUT_DIR: Path = DATA_DIR / "outputs"
    LOG_DIR: Path = BASE_DIR / "logs"

    # Processing configuration
    TARGET_SIZE: Tuple[int, int] = (224, 224)
    IMAGE_FORMAT: str = "PNG"
    MAX_WORKERS: int = 4
    OUTPUT_MODE: str = "B"

    # FFmpeg configuration
    FFMPEG_PATH: Optional[str] = None
    FFPROBE_PATH: Optional[str] = None
    FFMPEG_QUALITY: int = 1

    # Camera configuration
    CAMERA_NAMES: Tuple[str, ...] = (
        "cam_high",
        "cam_high_right",
        "cam_left_wrist",
        "cam_right_wrist"
    )

    # Logging configuration
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()
