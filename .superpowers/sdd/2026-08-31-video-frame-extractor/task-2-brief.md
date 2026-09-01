# Task 2: Configuration Management

**Files:**
- Create: `video_frame_extractor/src/config/__init__.py`
- Create: `video_frame_extractor/src/config/settings.py`
- Create: `video_frame_extractor/tests/test_config/__init__.py`
- Create: `video_frame_extractor/tests/test_config/test_settings.py`
- Modify: `video_frame_extractor/requirements.txt` (add pydantic-settings)

**Interfaces:**
- Consumes: None
- Produces:
  - `Settings(BaseSettings)`: configuration class with fields BASE_DIR, DATA_DIR, INPUT_DIR, OUTPUT_DIR, LOG_DIR, TARGET_SIZE, IMAGE_FORMAT, MAX_WORKERS, OUTPUT_MODE, FFMPEG_PATH, FFPROBE_PATH, FFMPEG_QUALITY, CAMERA_NAMES, LOG_LEVEL, LOG_FORMAT, LOG_DATE_FORMAT
  - `settings`: global Settings instance

**Context:**
Configuration management layer using pydantic-settings for environment variable support and validation.

**Global Constraints:**
- Python 3.8+ required
- Four camera names: cam_high, cam_high_right, cam_left_wrist, cam_right_wrist
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-2-report.md`

Follow task steps exactly from the plan. Do NOT dispatch subagents.
