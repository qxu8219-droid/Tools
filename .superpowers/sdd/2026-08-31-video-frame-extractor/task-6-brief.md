# Task 6: Video Service

**Files:**
- Create: `video_frame_extractor/src/services/video_service.py`
- Create: `video_frame_extractor/tests/test_services/test_video_service.py`

**Interfaces:**
- Consumes:
  - `FFmpegWrapper` from infrastructure.ffmpeg_wrapper
  - `VideoInfo`, `ValidationResult`, `CameraSet` from core.models
- Produces:
  - `VideoService`: class with methods `__init__(ffmpeg)`, `analyze_cameras(cameras) -> Dict[str, VideoInfo]`, `validate_frame_counts(video_infos) -> ValidationResult`, `extract_all_frames(video_path, output_dir) -> int`

**Context:**
Video processing service for analyzing camera videos and extracting frames.

**Global Constraints:**
- Python 3.8+ required
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-6-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
