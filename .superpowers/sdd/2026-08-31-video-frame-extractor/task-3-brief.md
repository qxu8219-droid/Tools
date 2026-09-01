# Task 3: FFmpeg Wrapper

**Files:**
- Create: `video_frame_extractor/src/infrastructure/__init__.py`
- Create: `video_frame_extractor/src/infrastructure/ffmpeg_wrapper.py`
- Create: `video_frame_extractor/tests/test_infrastructure/__init__.py`
- Create: `video_frame_extractor/tests/test_infrastructure/test_ffmpeg_wrapper.py`

**Interfaces:**
- Consumes:
  - `VideoInfo` from core.models
  - `FFmpegNotFoundError`, `VideoCorruptedError` from core.exceptions
- Produces:
  - `FFmpegWrapper`: class with methods `__init__(ffmpeg_path, ffprobe_path)`, `get_video_info(video_path) -> VideoInfo`, `extract_frames(video_path, output_pattern, quality) -> int`

**Context:**
FFmpeg wrapper for video processing operations. Verifies FFmpeg/FFprobe installation and provides methods to extract video metadata and frames.

**Global Constraints:**
- Python 3.8+ required
- FFmpeg must be available in system PATH
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-3-report.md`

Follow task steps exactly from the plan. Do NOT dispatch subagents.
