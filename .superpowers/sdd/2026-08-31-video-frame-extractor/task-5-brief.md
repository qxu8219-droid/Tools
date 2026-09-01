# Task 5: Episode Service

**Files:**
- Create: `video_frame_extractor/src/services/__init__.py`
- Create: `video_frame_extractor/src/services/episode_service.py`
- Create: `video_frame_extractor/tests/test_services/__init__.py`
- Create: `video_frame_extractor/tests/test_services/test_episode_service.py`

**Interfaces:**
- Consumes:
  - `FileRepository` from repositories.file_repository
  - `EpisodeMetadata`, `CameraSet` from core.models
- Produces:
  - `EpisodeService`: class with methods `__init__(file_repo, camera_names)`, `discover_episodes(input_dir) -> List[EpisodeMetadata]`, `_parse_episode(episode_dir) -> Optional[EpisodeMetadata]`

**Context:**
Episode discovery and management service. Scans for episodes, extracts session timestamps, sorts by timestamp, filters incomplete episodes, and reassigns sequential IDs.

**Global Constraints:**
- Python 3.8+ required
- Four camera names: cam_high, cam_high_right, cam_left_wrist, cam_right_wrist
- Session timestamp format: `session_YYYYMMDD_HHMMSS`
- Episode numbering starts from 000
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-5-report.md`

Follow task steps exactly from the plan. Do NOT dispatch subagents.
