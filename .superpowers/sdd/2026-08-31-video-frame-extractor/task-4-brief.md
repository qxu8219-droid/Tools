# Task 4: File Repository

**Files:**
- Create: `video_frame_extractor/src/repositories/__init__.py`
- Create: `video_frame_extractor/src/repositories/file_repository.py`
- Create: `video_frame_extractor/tests/test_repositories/__init__.py`
- Create: `video_frame_extractor/tests/test_repositories/test_file_repository.py`

**Interfaces:**
- Consumes:
  - `Settings` from config.settings
  - `OutputMode` from core.models
- Produces:
  - `FileRepository`: class with methods `__init__(settings)`, `scan_episodes(root_path) -> List[Path]`, `create_output_structure(output_dir, mode)`

**Context:**
File repository for episode scanning and output directory management. Uses repository pattern to abstract filesystem operations.

**Global Constraints:**
- Python 3.8+ required
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-4-report.md`

Follow task steps exactly from the plan. Do NOT dispatch subagents.
