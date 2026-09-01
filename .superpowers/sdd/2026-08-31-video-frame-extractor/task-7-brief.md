# Task 7: Image Service

**Files:**
- Create: `video_frame_extractor/src/services/image_service.py`
- Create: `video_frame_extractor/tests/test_services/test_image_service.py`

**Interfaces:**
- Consumes: None (uses Pillow directly)
- Produces:
  - `ImageService`: class with methods `__init__(target_size)`, `resize_image(input_path, output_path)`, `batch_resize(input_dir, output_paths, max_frames)`

**Context:**
Image processing service for resizing extracted frames to 224×224 using bilinear interpolation.

**Global Constraints:**
- Python 3.8+ required
- Output images: 224×224 PNG, RGB, bilinear interpolation (direct stretch)
- DRY, YAGNI, TDD principles

**Report file:** `.superpowers/sdd/2026-08-31-video-frame-extractor/task-7-report.md`

Follow task steps exactly. Do NOT dispatch subagents.
