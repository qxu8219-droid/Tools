# Task 11: Orchestration Service

**Files:**
- Create: `video_frame_extractor/src/services/orchestrator.py`
- Create: `video_frame_extractor/tests/test_services/test_orchestrator.py`

**Interfaces:**
- Consumes: All previously implemented services (EpisodeService, VideoService, ImageService, FileRepository, OutputStrategy, FFmpegWrapper)
- Produces:
  - `Orchestrator`: class with methods `__init__(...)`, `process_episodes(input_dir, output_dir, mode) -> List[ProcessingResult]`

**Context:**
Main orchestration service that coordinates the full extraction pipeline for all episodes.

**Global Constraints:**
- Python 3.8+ required
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-11-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
