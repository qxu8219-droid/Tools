# Task 12: Main Entry Point

**Files:**
- Create: `video_frame_extractor/src/__main__.py`
- Create: `video_frame_extractor/tests/test_main.py`

**Interfaces:**
- Consumes: All services, CLI commands, logger setup
- Produces:
  - `main()`: function that wires dependencies and runs orchestration
  - `if __name__ == "__main__"`: entry point

**Context:**
Application entry point that performs dependency injection and executes the full pipeline.

**Global Constraints:**
- Python 3.8+ required
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-12-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
