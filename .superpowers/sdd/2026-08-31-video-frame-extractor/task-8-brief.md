# Task 8: Output Strategy Pattern

**Files:**
- Create: `video_frame_extractor/src/services/output_strategy.py`
- Create: `video_frame_extractor/tests/test_services/test_output_strategy.py`

**Interfaces:**
- Consumes:
  - `OutputMode` from core.models
  - `Settings` from config.settings
- Produces:
  - `OutputStrategy(ABC)`: abstract base class with method `get_output_path(episode_id, camera, frame_id, output_dir) -> Path`
  - `SeparateDirectoryStrategy(OutputStrategy)`: implements SEPARATE mode
  - `SharedDirectoryStrategy(OutputStrategy)`: implements SHARED mode
  - `OutputStrategyFactory`: static method `create(mode, settings) -> OutputStrategy`

**Context:**
Strategy pattern for output path generation supporting both SEPARATE and SHARED output modes.

**Global Constraints:**
- Python 3.8+ required
- File naming: `episode_{episode_id:03d}_frame_{frame_id:06d}.png`
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-8-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
