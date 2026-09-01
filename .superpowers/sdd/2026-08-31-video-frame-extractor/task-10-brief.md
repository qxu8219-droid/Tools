# Task 10: CLI Commands and Argument Parsing

**Files:**
- Create: `video_frame_extractor/src/cli/__init__.py`
- Create: `video_frame_extractor/src/cli/commands.py`
- Create: `video_frame_extractor/tests/test_cli/__init__.py`
- Create: `video_frame_extractor/tests/test_cli/test_commands.py`

**Interfaces:**
- Consumes: None (entry point)
- Produces:
  - `parse_arguments() -> argparse.Namespace`: function that parses CLI arguments
  - Standard CLI interface with --input, --output, --mode, --workers flags

**Context:**
CLI argument parsing using argparse.

**Global Constraints:**
- Python 3.8+ required
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-10-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
