# Task 1: Core Data Models and Exceptions

**Files:**
- Create: `video_frame_extractor/src/core/__init__.py`
- Create: `video_frame_extractor/src/core/models.py`
- Create: `video_frame_extractor/src/core/exceptions.py`
- Create: `video_frame_extractor/tests/__init__.py`
- Create: `video_frame_extractor/tests/test_core/__init__.py`
- Create: `video_frame_extractor/tests/test_core/test_models.py`

**Interfaces:**
- Consumes: None (foundation layer)
- Produces:
  - `OutputMode(Enum)`: values SEPARATE="A", SHARED="B"
  - `VideoInfo(dataclass)`: fields path, width, height, fps, frame_count, duration
  - `CameraSet(dataclass)`: fields cam_high, cam_high_right, cam_left_wrist, cam_right_wrist; methods to_dict(), is_complete()
  - `EpisodeMetadata(dataclass)`: fields episode_id, original_path, session_timestamp, cameras, video_infos
  - `ValidationResult(dataclass)`: fields is_valid, min_frame_count, warnings, errors
  - `ProcessingResult(dataclass)`: fields episode_id, success, frames_extracted, warnings, errors, processing_time
  - `FFmpegNotFoundError(Exception)`
  - `VideoCorruptedError(Exception)`
  - `InsufficientDiskSpaceError(Exception)`
  - `InvalidConfigurationError(Exception)`

**Context:**
This is the foundation layer for the video frame extractor. You're building data models that represent episodes, camera sets, video metadata, and validation results. These models will be consumed by all higher layers (services, repositories).

**Global Constraints (from plan):**
- Python 3.8+ required
- Four camera names: cam_high, cam_high_right, cam_left_wrist, cam_right_wrist
- DRY, YAGNI, TDD principles apply throughout

**Report file:** Write your full report to `.superpowers/sdd/2026-08-31-video-frame-extractor/task-1-report.md`

**Instructions:**
1. Follow the task steps exactly as written in the brief
2. Run tests after each implementation step
3. Self-review your code before committing
4. Return: status (DONE/DONE_WITH_CONCERNS/NEEDS_CONTEXT/BLOCKED), commits, test summary, and concerns

Do NOT dispatch any subagents. Review comes from me after your report.
