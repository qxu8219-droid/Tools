# Task 9: Logger Configuration

**Files:**
- Create: `video_frame_extractor/src/infrastructure/logger.py`
- Create: `video_frame_extractor/tests/test_infrastructure/test_logger.py`

**Interfaces:**
- Consumes: `Settings` from config.settings
- Produces:
  - `setup_logger(settings) -> logging.Logger`: function that configures logging with file and console handlers

**Context:**
Logging configuration with dual output (file + console) handlers.

**Global Constraints:**
- Python 3.8+ required
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-9-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
