from pathlib import Path
from src.config.settings import Settings

def test_settings_has_correct_default_values():
    """Settings should have sensible default values"""
    settings = Settings()

    assert settings.TARGET_SIZE == (224, 224)
    assert settings.IMAGE_FORMAT == "PNG"
    assert settings.MAX_WORKERS == 4
    assert settings.OUTPUT_MODE == "B"
    assert settings.CAMERA_NAMES == (
        "cam_high",
        "cam_high_right",
        "cam_left_wrist",
        "cam_right_wrist"
    )
    assert settings.LOG_LEVEL == "INFO"

def test_settings_paths_are_pathlib_objects():
    """All directory settings should be Path objects"""
    settings = Settings()

    assert isinstance(settings.BASE_DIR, Path)
    assert isinstance(settings.DATA_DIR, Path)
    assert isinstance(settings.INPUT_DIR, Path)
    assert isinstance(settings.OUTPUT_DIR, Path)
    assert isinstance(settings.LOG_DIR, Path)
